"""
main.py
───────
FastAPI application entry point.

Startup sequence:
  1. Create all SQLAlchemy tables (idempotent)
  2. Pre-warm the sentence-transformer model (avoids cold-start on first query)
  3. Mount all API routers

CORS is configured to allow the React frontend origin(s) defined in .env.
"""
import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from config import settings
from db.database import engine, Base
from db.models import Company, Conversation, Message, Document, Feedback  # noqa – ensure tables are registered
from api.chat import router as chat_router
from api.admin import router as admin_router
from api.analytics import router as analytics_router

logging.basicConfig(
    level=logging.DEBUG if settings.DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s – %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Runs once on startup and once on shutdown."""
    # ── Startup ───────────────────────────────────────────────────────────────

    # Validate critical environment variables early so the error is obvious
    if not settings.GROQ_API_KEY:
        raise RuntimeError(
            "\n\n"
            "╔══════════════════════════════════════════════════════════════╗\n"
            "║  GROQ_API_KEY is not set!                                    ║\n"
            "║  1. Get a free key at https://console.groq.com               ║\n"
            "║  2. Add it to your .env file:  GROQ_API_KEY=gsk_...          ║\n"
            "╚══════════════════════════════════════════════════════════════╝\n"
        )

    logger.info("Creating database tables…")
    Base.metadata.create_all(bind=engine)
    logger.info("Database ready.")

    # Pre-warm the embedding model so the first upload/query isn't slow
    logger.info("Pre-loading sentence-transformer embedding model…")
    try:
        from core.rag import rag_pipeline  # noqa – triggers model load
        logger.info("Embedding model loaded.")
    except Exception as e:
        logger.warning(f"Could not pre-load embedding model: {e}")

    logger.info("🚀 Autonomous Support Copilot backend is ready.")
    yield

    # ── Shutdown ──────────────────────────────────────────────────────────────
    logger.info("Shutting down…")


app = FastAPI(
    title="Autonomous Support Copilot API",
    description=(
        "Backend for an AI-powered customer support system featuring RAG, "
        "intent detection, auto-escalation, and a feedback learning loop."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",       # Swagger UI at /docs
    redoc_url="/redoc",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(chat_router)
app.include_router(admin_router)
app.include_router(analytics_router)


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/health", tags=["Health"])
def health():
    """Simple health check used by Railway / load balancers."""
    return {"status": "ok", "service": settings.APP_NAME}


@app.get("/", tags=["Health"])
def root():
    return {
        "message": "Autonomous Support Copilot API",
        "docs": "/docs",
        "health": "/health",
    }
