"""
api/analytics.py
────────────────
Analytics endpoints for the admin dashboard.

GET /api/analytics/overview    – summary KPIs
GET /api/analytics/intents     – intent distribution
GET /api/analytics/volume      – daily conversation + escalation volume
GET /api/analytics/documents   – top knowledge-base documents by feedback weight
"""
import logging
from datetime import datetime, timedelta
from collections import defaultdict
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from sqlalchemy import func

from db.database import get_db
from db.models import Conversation, Message, Feedback, Document
from models.schemas import OverviewStats, IntentStat, DailyVolume, AnalyticsResponse
from utils.auth import get_current_company_id
from core.rag import rag_pipeline

router = APIRouter(prefix="/api/analytics", tags=["Analytics"])
logger = logging.getLogger(__name__)


@router.get("/overview", response_model=OverviewStats)
def get_overview(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Aggregate KPIs for the admin dashboard header cards."""
    total = db.query(Conversation).filter_by(company_id=company_id).count()
    resolved = db.query(Conversation).filter_by(company_id=company_id, status="resolved").count()
    escalated = db.query(Conversation).filter_by(company_id=company_id, escalated=True).count()

    total_messages = (
        db.query(func.sum(Conversation.message_count))
        .filter_by(company_id=company_id)
        .scalar() or 0
    )

    positive_fb = (
        db.query(Feedback)
        .join(Conversation, Feedback.conversation_id == Conversation.id)
        .filter(Conversation.company_id == company_id, Feedback.rating == "positive")
        .count()
    )
    total_fb = (
        db.query(Feedback)
        .join(Conversation, Feedback.conversation_id == Conversation.id)
        .filter(Conversation.company_id == company_id)
        .count()
    )

    kb_chunks = rag_pipeline.get_chunk_count(company_id)

    return OverviewStats(
        total_conversations=total,
        resolved_count=resolved,
        escalated_count=escalated,
        resolution_rate=round(resolved / total, 4) if total else 0.0,
        avg_messages_per_session=round(total_messages / total, 2) if total else 0.0,
        positive_feedback_rate=round(positive_fb / total_fb, 4) if total_fb else 0.0,
        total_messages=total_messages,
        knowledge_base_chunks=kb_chunks,
    )


@router.get("/intents", response_model=list[IntentStat])
def get_intent_distribution(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Breakdown of all classified intents for this company's conversations."""
    rows = (
        db.query(Message.intent, func.count(Message.id).label("cnt"))
        .join(Conversation, Message.conversation_id == Conversation.id)
        .filter(
            Conversation.company_id == company_id,
            Message.role == "user",
            Message.intent.isnot(None),
        )
        .group_by(Message.intent)
        .all()
    )

    total = sum(r.cnt for r in rows) or 1
    return [
        IntentStat(
            intent=r.intent,
            count=r.cnt,
            percentage=round(r.cnt / total * 100, 1),
        )
        for r in sorted(rows, key=lambda x: x.cnt, reverse=True)
    ]


@router.get("/volume", response_model=list[DailyVolume])
def get_daily_volume(
    days: int = 30,
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Conversation + escalation counts per day for the last `days` days."""
    since = datetime.utcnow() - timedelta(days=days)

    conversations = (
        db.query(Conversation)
        .filter(
            Conversation.company_id == company_id,
            Conversation.created_at >= since,
        )
        .all()
    )

    daily_conv: dict[str, int] = defaultdict(int)
    daily_esc: dict[str, int] = defaultdict(int)

    for conv in conversations:
        date_str = conv.created_at.strftime("%Y-%m-%d") if conv.created_at else "unknown"
        daily_conv[date_str] += 1
        if conv.escalated:
            daily_esc[date_str] += 1

    # Fill in all days in range (even zero-volume days)
    result = []
    for i in range(days):
        date = (datetime.utcnow() - timedelta(days=days - i - 1)).strftime("%Y-%m-%d")
        result.append(
            DailyVolume(
                date=date,
                conversations=daily_conv.get(date, 0),
                escalations=daily_esc.get(date, 0),
            )
        )

    return result


@router.get("/documents")
def get_document_performance(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Return knowledge-base documents ranked by their average feedback weight."""
    top_docs = rag_pipeline.get_top_documents(company_id, limit=10)
    return {"documents": top_docs}


@router.get("/full", response_model=AnalyticsResponse)
def get_full_analytics(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Single endpoint that returns all analytics data (reduces frontend requests)."""
    overview = get_overview(company_id, db)
    intents = get_intent_distribution(company_id, db)
    volume = get_daily_volume(30, company_id, db)
    docs = get_document_performance(company_id, db)

    return AnalyticsResponse(
        overview=overview,
        intent_distribution=intents,
        daily_volume=volume,
        top_documents=docs["documents"],
    )
