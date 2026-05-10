"""
db/models.py
────────────
SQLAlchemy ORM table definitions.

Tables
------
Company      – one row per client company (auth + config)
Conversation – one chat session
Message      – individual messages inside a conversation
Document     – uploaded knowledge-base files
Feedback     – thumbs-up / thumbs-down per AI response
"""
from sqlalchemy import (
    Column, Integer, String, Float, Boolean,
    DateTime, Text, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from datetime import datetime
from .database import Base


class Company(Base):
    """
    Represents a client company that has integrated the copilot.
    Each company has their own:
      - JWT-authenticated admin account
      - Isolated knowledge base (ChromaDB collection)
      - Custom bot persona and escalation rules
    """
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    email = Column(String(200), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)

    # ── Bot Persona ───────────────────────────────────────────────────────────
    bot_name = Column(String(100), default="Aria")
    bot_personality = Column(
        Text,
        default=(
            "You are a professional and empathetic customer support assistant. "
            "Always be concise, helpful, and solution-focused. "
            "Acknowledge the customer's frustration when appropriate."
        )
    )
    primary_color = Column(String(7), default="#3B82F6")  # hex colour for widget
    welcome_message = Column(
        Text,
        default="Hi! I'm here to help. What can I assist you with today?"
    )

    # ── Escalation Rules ──────────────────────────────────────────────────────
    escalation_threshold = Column(Float, default=0.45)
    escalation_email = Column(String(200), nullable=True)
    max_failed_attempts = Column(Integer, default=3)
    escalation_message = Column(
        Text,
        default=(
            "I'm connecting you with a human agent who can better assist you. "
            "Please expect a response within 1 business day."
        )
    )

    # ── Metadata ──────────────────────────────────────────────────────────────
    created_at = Column(DateTime, default=datetime.utcnow)
    is_active = Column(Boolean, default=True)

    # ── Relationships ─────────────────────────────────────────────────────────
    conversations = relationship("Conversation", back_populates="company", cascade="all, delete")
    documents = relationship("Document", back_populates="company", cascade="all, delete")


class Conversation(Base):
    """
    A single support session. One session_id per browser tab / widget instance.
    Tracks the lifecycle: active → resolved | escalated.
    """
    __tablename__ = "conversations"

    id = Column(Integer, primary_key=True, index=True)
    session_id = Column(String(100), unique=True, nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)

    # ── Customer Info (optional) ──────────────────────────────────────────────
    customer_email = Column(String(200), nullable=True)

    # ── Lifecycle ─────────────────────────────────────────────────────────────
    status = Column(String(30), default="active")   # active | resolved | escalated
    escalated = Column(Boolean, default=False)
    escalation_reason = Column(Text, nullable=True)

    # ── Performance Metrics ───────────────────────────────────────────────────
    message_count = Column(Integer, default=0)
    failed_attempts = Column(Integer, default=0)   # consecutive low-confidence responses
    resolution_time_seconds = Column(Integer, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # ── Relationships ─────────────────────────────────────────────────────────
    company = relationship("Company", back_populates="conversations")
    messages = relationship("Message", back_populates="conversation", cascade="all, delete")
    feedback_items = relationship("Feedback", back_populates="conversation", cascade="all, delete")


class Message(Base):
    """
    A single message (user or assistant) within a conversation.
    Stores intent classification results and which RAG chunks were used,
    enabling the feedback learning loop to update chunk weights.
    """
    __tablename__ = "messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)

    role = Column(String(20), nullable=False)          # "user" | "assistant"
    content = Column(Text, nullable=False)

    # ── NLP Metadata ──────────────────────────────────────────────────────────
    intent = Column(String(60), nullable=True)
    intent_confidence = Column(Float, nullable=True)
    sentiment = Column(String(20), nullable=True)      # positive | neutral | negative

    # ── RAG Provenance ────────────────────────────────────────────────────────
    rag_used = Column(Boolean, default=False)
    retrieved_chunk_ids = Column(JSON, nullable=True)  # list[str] – for feedback loop

    # ── Escalation ────────────────────────────────────────────────────────────
    escalation_triggered = Column(Boolean, default=False)

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


class Document(Base):
    """
    Metadata record for each file uploaded to the knowledge base.
    Actual text lives in ChromaDB; this table tracks file-level info.
    """
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False)

    filename = Column(String(300), nullable=False)
    file_type = Column(String(20), nullable=False)   # pdf | docx | txt | csv
    chunk_count = Column(Integer, default=0)
    status = Column(String(20), default="processing")  # processing | ready | error
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)

    company = relationship("Company", back_populates="documents")


class Feedback(Base):
    """
    User feedback on a specific AI response.
    The feedback learning loop reads these to adjust ChromaDB chunk weights:
      thumbs-up  → boost retrieved chunks (weight × 1.1)
      thumbs-down → reduce retrieved chunks (weight × 0.93)
    Over time this steers the retrieval system toward chunks that generate
    well-received responses.
    """
    __tablename__ = "feedback"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("conversations.id"), nullable=False)
    message_id = Column(Integer, ForeignKey("messages.id"), nullable=True)

    rating = Column(String(10), nullable=False)         # "positive" | "negative"
    comment = Column(Text, nullable=True)
    chunk_ids_used = Column(JSON, nullable=True)        # which chunks to re-weight

    created_at = Column(DateTime, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="feedback_items")
