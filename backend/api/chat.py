"""
api/chat.py
───────────
Customer-facing chat pipeline.

Key fix: Low confidence increments failed_attempts counter but does NOT
immediately escalate. This prevents every first message from being escalated.
Escalation only happens on: explicit request / very_negative sentiment / too many failures.
"""
import logging
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Company, Conversation, Message, Feedback
from models.schemas import (
    ChatRequest, ChatResponse, SourceReference,
    FeedbackRequest, ConversationHistoryItem, MessageResponse,
)
from core.llm import llm_client
from core.rag import rag_pipeline
from core.escalation import escalation_engine
from core.intent import classify_with_fallback
from config import settings

router = APIRouter(prefix="/api/chat", tags=["Chat"])
logger = logging.getLogger(__name__)


def _get_or_create_conversation(session_id, company_id, customer_email, db):
    conv = db.query(Conversation).filter_by(session_id=session_id).first()
    if not conv:
        conv = Conversation(
            session_id=session_id,
            company_id=company_id,
            customer_email=customer_email,
            status="active",
            failed_attempts=0,
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
    return conv


def _build_history(conversation, db):
    msgs = (
        db.query(Message)
        .filter_by(conversation_id=conversation.id)
        .order_by(Message.created_at.asc())
        .limit(8)
        .all()
    )
    return [{"role": m.role, "content": m.content} for m in msgs]


@router.post("/message", response_model=ChatResponse)
def send_message(payload: ChatRequest, db: Session = Depends(get_db)):
    # ── 1. Validate company ───────────────────────────────────────────────────
    company = db.query(Company).filter_by(id=payload.company_id, is_active=True).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    # ── 2. Conversation ───────────────────────────────────────────────────────
    conv = _get_or_create_conversation(
        payload.session_id, payload.company_id, payload.customer_email, db
    )

    # Already escalated — just remind them
    if conv.escalated:
        return ChatResponse(
            message_id=0,
            session_id=payload.session_id,
            response=(
                company.escalation_message
                + (" You can email us at **" + company.escalation_email + "**." if company.escalation_email else "")
            ),
            intent="escalation_request",
            intent_confidence=1.0,
            sentiment="neutral",
            escalated=True,
            escalation_reason="Conversation already escalated.",
            sources=[],
            rag_used=False,
        )

    # ── 3. Store user message ─────────────────────────────────────────────────
    user_msg = Message(conversation_id=conv.id, role="user", content=payload.message)
    db.add(user_msg)
    conv.message_count = (conv.message_count or 0) + 1
    db.commit()
    db.refresh(user_msg)

    # ── 4. Intent + sentiment classification ─────────────────────────────────
    company_context = f"{company.name}: {company.bot_personality[:120]}"
    try:
        clf = classify_with_fallback(
            message=payload.message,
            llm_classify_fn=llm_client.classify_message,
            company_context=company_context,
        )
        intent = clf.get("intent", "general_inquiry")
        confidence = float(clf.get("confidence", 0.65))
        sentiment = clf.get("sentiment", "neutral")
    except Exception as e:
        logger.error(f"Classification exception: {e}")
        intent, confidence, sentiment = "general_inquiry", 0.65, "neutral"

    user_msg.intent = intent
    user_msg.intent_confidence = confidence
    user_msg.sentiment = sentiment
    db.commit()

    logger.info(
        f"[{payload.session_id[:8]}] intent={intent} "
        f"conf={confidence:.2f} sentiment={sentiment} "
        f"failed={conv.failed_attempts}"
    )

    # ── 5. Escalation check ───────────────────────────────────────────────────
    # IMPORTANT: confidence alone does NOT escalate on first message.
    # Low confidence just increments failed_attempts (done in step 8).
    should_escalate, escalation_reason = escalation_engine.should_escalate(
        intent=intent,
        intent_confidence=confidence,
        sentiment=sentiment,
        failed_attempts=conv.failed_attempts or 0,
        company_threshold=company.escalation_threshold,
        company_max_attempts=company.max_failed_attempts,
    )

    if should_escalate:
        conv.escalated = True
        conv.status = "escalated"
        conv.escalation_reason = escalation_reason

        esc_text = escalation_engine.get_escalation_response(
            escalation_reason, company.escalation_message, company.escalation_email
        )
        asst = Message(
            conversation_id=conv.id, role="assistant", content=esc_text,
            intent=intent, intent_confidence=confidence, sentiment=sentiment,
            escalation_triggered=True, rag_used=False,
        )
        db.add(asst)
        db.commit()
        db.refresh(asst)

        return ChatResponse(
            message_id=asst.id, session_id=payload.session_id,
            response=esc_text, intent=intent, intent_confidence=confidence,
            sentiment=sentiment, escalated=True,
            escalation_reason=escalation_reason, sources=[], rag_used=False,
        )

    # ── 6. RAG retrieval ──────────────────────────────────────────────────────
    retrieved_chunks = []
    try:
        retrieved_chunks = rag_pipeline.retrieve(
            company_id=payload.company_id,
            query=payload.message,
            top_k=settings.RAG_TOP_K,
        )
    except Exception as e:
        logger.warning(f"RAG retrieval failed, answering without context: {e}")

    chunk_ids = [c["id"] for c in retrieved_chunks]
    rag_used = bool(retrieved_chunks)

    # ── 7. LLM response generation ────────────────────────────────────────────
    history = _build_history(conv, db)
    try:
        ai_response = llm_client.generate_response(
            user_message=payload.message,
            context_chunks=retrieved_chunks,
            conversation_history=history,
            company_name=company.name,
            bot_name=company.bot_name,
            bot_personality=company.bot_personality,
            intent=intent,
        )
    except Exception as e:
        logger.error(f"LLM generation failed: {e}")
        ai_response = (
            "I'm having a little trouble right now. "
            "Could you rephrase your question? "
            "If you keep having issues, I can connect you with our team."
        )

    # ── 8. Track failed attempts ───────────────────────────────────────────────
    if confidence < company.escalation_threshold:
        conv.failed_attempts = (conv.failed_attempts or 0) + 1
    else:
        conv.failed_attempts = 0

    # ── 9. Store assistant message ────────────────────────────────────────────
    asst = Message(
        conversation_id=conv.id, role="assistant", content=ai_response,
        intent=intent, intent_confidence=confidence, sentiment=sentiment,
        rag_used=rag_used, retrieved_chunk_ids=chunk_ids,
        escalation_triggered=False,
    )
    db.add(asst)
    conv.message_count = (conv.message_count or 0) + 1
    db.commit()
    db.refresh(asst)

    # ── 10. Source references ─────────────────────────────────────────────────
    sources, seen = [], set()
    for chunk in retrieved_chunks:
        fname = chunk["metadata"].get("filename", "Knowledge Base")
        if fname not in seen and chunk["similarity"] > 0.2:
            sources.append(SourceReference(
                filename=fname,
                snippet=chunk["text"][:150] + ("…" if len(chunk["text"]) > 150 else ""),
                similarity=chunk["similarity"],
            ))
            seen.add(fname)

    return ChatResponse(
        message_id=asst.id, session_id=payload.session_id,
        response=ai_response, intent=intent, intent_confidence=confidence,
        sentiment=sentiment, escalated=False, escalation_reason=None,
        sources=sources, rag_used=rag_used,
    )


@router.post("/feedback", response_model=MessageResponse)
def submit_feedback(payload: FeedbackRequest, db: Session = Depends(get_db)):
    msg = db.query(Message).filter_by(id=payload.message_id).first()
    if not msg:
        raise HTTPException(status_code=404, detail="Message not found")
    conv = db.query(Conversation).filter_by(session_id=payload.session_id).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    fb = Feedback(
        conversation_id=conv.id, message_id=payload.message_id,
        rating=payload.rating, comment=payload.comment,
        chunk_ids_used=msg.retrieved_chunk_ids,
    )
    db.add(fb)

    if payload.rating == "positive":
        conv.status = "resolved"
        if conv.created_at:
            conv.resolution_time_seconds = int(
                (datetime.utcnow() - conv.created_at).total_seconds()
            )
    db.commit()

    if msg.retrieved_chunk_ids:
        try:
            rag_pipeline.apply_feedback(
                company_id=conv.company_id,
                chunk_ids=msg.retrieved_chunk_ids,
                positive=(payload.rating == "positive"),
            )
        except Exception as e:
            logger.warning(f"Feedback weight update skipped: {e}")

    return MessageResponse(message="Feedback recorded. Thank you!")


@router.get("/history/{session_id}", response_model=list[ConversationHistoryItem])
def get_history(session_id: str, db: Session = Depends(get_db)):
    conv = db.query(Conversation).filter_by(session_id=session_id).first()
    if not conv:
        return []
    return (
        db.query(Message)
        .filter_by(conversation_id=conv.id)
        .order_by(Message.created_at.asc())
        .all()
    )
