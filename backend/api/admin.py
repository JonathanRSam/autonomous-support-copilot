"""
api/admin.py
────────────
Company admin endpoints. All routes except register/login require a valid JWT.

POST /api/admin/register     – create a new company account
POST /api/admin/login        – returns JWT access token
GET  /api/admin/config       – get current bot configuration
PUT  /api/admin/config       – update bot configuration
POST /api/admin/documents    – upload a knowledge-base file
GET  /api/admin/documents    – list all documents for this company
DELETE /api/admin/documents/{id} – delete a document + its chunks
GET  /api/admin/conversations – paginated list of recent conversations
GET  /api/admin/widget-snippet – returns embed code for this company's widget
"""
import uuid
import logging
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, status
from sqlalchemy.orm import Session

from db.database import get_db
from db.models import Company, Conversation, Document, Message
from models.schemas import (
    CompanyRegister, CompanyLogin, TokenResponse,
    BotConfig, BotConfigResponse,
    DocumentResponse, MessageResponse,
)
from utils.auth import hash_password, verify_password, create_access_token, get_current_company_id
from utils.document_processor import process_document
from core.rag import rag_pipeline
from config import settings

router = APIRouter(prefix="/api/admin", tags=["Admin"])
logger = logging.getLogger(__name__)

ALLOWED_EXTENSIONS = {"pdf", "docx", "txt", "csv"}
MAX_FILE_SIZE_MB = 20


# ─────────────────────────────────────────────────────────────────────────────
# Auth
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(payload: CompanyRegister, db: Session = Depends(get_db)):
    """Create a new company account. Returns a JWT token immediately."""
    existing = db.query(Company).filter_by(email=payload.email.lower()).first()
    if existing:
        raise HTTPException(status_code=409, detail="Email already registered")

    company = Company(
        name=payload.company_name,
        email=payload.email.lower(),
        hashed_password=hash_password(payload.password),
    )
    db.add(company)
    db.commit()
    db.refresh(company)

    token = create_access_token({"company_id": company.id, "email": company.email})
    return TokenResponse(
        access_token=token,
        company_id=company.id,
        company_name=company.name,
    )


@router.post("/login", response_model=TokenResponse)
def login(payload: CompanyLogin, db: Session = Depends(get_db)):
    """Authenticate and return a JWT token."""
    company = db.query(Company).filter_by(email=payload.email.lower()).first()
    if not company or not verify_password(payload.password, company.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    token = create_access_token({"company_id": company.id, "email": company.email})
    return TokenResponse(
        access_token=token,
        company_id=company.id,
        company_name=company.name,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Bot Configuration
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/config", response_model=BotConfigResponse)
def get_config(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Return the company's current bot configuration."""
    company = db.query(Company).filter_by(id=company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    return BotConfigResponse(
        company_name=company.name,
        company_id=company.id,
        bot_name=company.bot_name,
        bot_personality=company.bot_personality,
        primary_color=company.primary_color,
        welcome_message=company.welcome_message,
        escalation_threshold=company.escalation_threshold,
        escalation_email=company.escalation_email,
        max_failed_attempts=company.max_failed_attempts,
        escalation_message=company.escalation_message,
    )


@router.put("/config", response_model=BotConfigResponse)
def update_config(
    payload: BotConfig,
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Update bot configuration. Only provided fields are changed (PATCH semantics)."""
    company = db.query(Company).filter_by(id=company_id).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")

    update_data = payload.model_dump(exclude_none=True)
    for field, value in update_data.items():
        setattr(company, field, value)

    db.commit()
    db.refresh(company)

    return BotConfigResponse(
        company_name=company.name,
        company_id=company.id,
        bot_name=company.bot_name,
        bot_personality=company.bot_personality,
        primary_color=company.primary_color,
        welcome_message=company.welcome_message,
        escalation_threshold=company.escalation_threshold,
        escalation_email=company.escalation_email,
        max_failed_attempts=company.max_failed_attempts,
        escalation_message=company.escalation_message,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Knowledge Base Management
# ─────────────────────────────────────────────────────────────────────────────

@router.post("/documents", response_model=DocumentResponse, status_code=201)
async def upload_document(
    file: UploadFile = File(...),
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """
    Upload a PDF, DOCX, TXT, or CSV file to the company's knowledge base.

    The file is:
    1. Validated (type + size)
    2. Processed into text chunks
    3. Embedded via sentence-transformers
    4. Stored in ChromaDB (isolated collection per company)
    5. Metadata recorded in SQLite
    """
    # Validate extension
    ext = file.filename.rsplit(".", 1)[-1].lower() if "." in file.filename else ""
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"File type '.{ext}' not supported. Allowed: {', '.join(ALLOWED_EXTENSIONS)}",
        )

    # Read file bytes
    file_bytes = await file.read()

    # Validate size
    size_mb = len(file_bytes) / (1024 * 1024)
    if size_mb > MAX_FILE_SIZE_MB:
        raise HTTPException(
            status_code=413,
            detail=f"File too large ({size_mb:.1f} MB). Maximum is {MAX_FILE_SIZE_MB} MB.",
        )

    # Create DB record (status = processing)
    document_id = str(uuid.uuid4())
    doc_record = Document(
        company_id=company_id,
        filename=file.filename,
        file_type=ext,
        status="processing",
    )
    db.add(doc_record)
    db.commit()
    db.refresh(doc_record)

    try:
        # Process file → chunks
        chunks = process_document(
            file_bytes=file_bytes,
            filename=file.filename,
            document_id=document_id,
            chunk_size=settings.RAG_CHUNK_SIZE,
            chunk_overlap=settings.RAG_CHUNK_OVERLAP,
        )

        if not chunks:
            doc_record.status = "error"
            doc_record.error_message = "No extractable text found in file."
            db.commit()
            raise HTTPException(status_code=422, detail="Could not extract text from file.")

        # Embed + store in ChromaDB
        rag_pipeline.add_chunks(company_id=company_id, chunks=chunks)

        # Update DB record
        doc_record.status = "ready"
        doc_record.chunk_count = len(chunks)
        db.commit()
        db.refresh(doc_record)

        logger.info(
            f"Document '{file.filename}' processed: {len(chunks)} chunks "
            f"for company {company_id}"
        )

    except HTTPException:
        raise
    except Exception as e:
        doc_record.status = "error"
        doc_record.error_message = str(e)
        db.commit()
        logger.error(f"Document processing error: {e}")
        raise HTTPException(status_code=500, detail=f"Processing failed: {str(e)}")

    return doc_record


@router.get("/documents", response_model=list[DocumentResponse])
def list_documents(
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """List all knowledge-base documents for this company."""
    return (
        db.query(Document)
        .filter_by(company_id=company_id)
        .order_by(Document.created_at.desc())
        .all()
    )


@router.delete("/documents/{document_id}", response_model=MessageResponse)
def delete_document(
    document_id: int,
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Delete a document and all its associated vector embeddings."""
    doc = db.query(Document).filter_by(id=document_id, company_id=company_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    # Remove from ChromaDB
    rag_pipeline.delete_document(company_id=company_id, document_id=str(document_id))

    # Remove from SQL
    db.delete(doc)
    db.commit()

    return MessageResponse(message=f"Document '{doc.filename}' deleted successfully.")


# ─────────────────────────────────────────────────────────────────────────────
# Conversation Management
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/conversations")
def list_conversations(
    page: int = 1,
    page_size: int = 20,
    status_filter: str = None,
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Paginated list of conversations. Optionally filter by status."""
    query = db.query(Conversation).filter_by(company_id=company_id)

    if status_filter:
        query = query.filter_by(status=status_filter)

    total = query.count()
    conversations = (
        query.order_by(Conversation.updated_at.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "conversations": [
            {
                "id": c.id,
                "session_id": c.session_id,
                "status": c.status,
                "escalated": c.escalated,
                "message_count": c.message_count,
                "customer_email": c.customer_email,
                "created_at": c.created_at.isoformat() if c.created_at else None,
                "updated_at": c.updated_at.isoformat() if c.updated_at else None,
            }
            for c in conversations
        ],
    }


@router.get("/conversations/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: int,
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """Get all messages in a specific conversation (admin view)."""
    conv = db.query(Conversation).filter_by(
        id=conversation_id, company_id=company_id
    ).first()
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    messages = (
        db.query(Message)
        .filter_by(conversation_id=conversation_id)
        .order_by(Message.created_at.asc())
        .all()
    )

    return {
        "conversation": {
            "id": conv.id,
            "status": conv.status,
            "escalated": conv.escalated,
            "escalation_reason": conv.escalation_reason,
        },
        "messages": [
            {
                "id": m.id,
                "role": m.role,
                "content": m.content,
                "intent": m.intent,
                "intent_confidence": m.intent_confidence,
                "sentiment": m.sentiment,
                "rag_used": m.rag_used,
                "escalation_triggered": m.escalation_triggered,
                "created_at": m.created_at.isoformat() if m.created_at else None,
            }
            for m in messages
        ],
    }


# ─────────────────────────────────────────────────────────────────────────────
# Widget Embed Code
# ─────────────────────────────────────────────────────────────────────────────

@router.get("/widget-config/{company_id}")
def get_widget_config(company_id: int, db: Session = Depends(get_db)):
    """
    Public endpoint — returns branding data for the chat widget.
    No auth required so the customer-facing widget can load the bot's name,
    colour, and welcome message without an admin token.
    """
    company = db.query(Company).filter_by(id=company_id, is_active=True).first()
    if not company:
        raise HTTPException(status_code=404, detail="Company not found")
    return {
        "company_name": company.name,
        "bot_name": company.bot_name,
        "primary_color": company.primary_color,
        "welcome_message": company.welcome_message,
    }


@router.get("/widget-snippet")
def get_widget_snippet(
    frontend_url: str = "https://your-app.vercel.app",
    company_id: int = Depends(get_current_company_id),
    db: Session = Depends(get_db),
):
    """
    Returns an HTML snippet the company can paste into their website
    to embed this chat widget as an iframe.
    """
    snippet = f"""<!-- Autonomous Support Copilot – paste before </body> -->
<style>
  #support-copilot-widget {{
    position: fixed; bottom: 24px; right: 24px;
    width: 400px; height: 600px;
    border: none; border-radius: 16px;
    box-shadow: 0 20px 60px rgba(0,0,0,0.3);
    z-index: 9999;
  }}
</style>
<iframe
  id="support-copilot-widget"
  src="{frontend_url}/?company_id={company_id}"
  title="Customer Support">
</iframe>"""

    return {"snippet": snippet, "company_id": company_id}
