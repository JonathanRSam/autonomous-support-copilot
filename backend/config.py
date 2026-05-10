"""
config.py — centralised settings loaded from .env
"""
from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Autonomous Support Copilot"
    DEBUG: bool = False
    SECRET_KEY: str = "change-this-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 1440  # 24 hours

    # Groq — current active models as of 2025
    GROQ_API_KEY: str = ""
    GROQ_MODEL: str = "llama-3.3-70b-versatile"       # main response model
    GROQ_FAST_MODEL: str = "llama-3.1-8b-instant"     # fast classification model

    # Embeddings (local, no API key)
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"

    # ChromaDB
    CHROMA_PERSIST_DIR: str = "./chroma_db"

    # Database
    DATABASE_URL: str = "sqlite:///./support_copilot.db"

    # CORS — comma-separated list of allowed frontend origins
    ALLOWED_ORIGINS: str = "http://localhost:5173,http://localhost:3000"

    @property
    def cors_origins(self) -> List[str]:
        return [o.strip() for o in self.ALLOWED_ORIGINS.split(",") if o.strip()]

    # RAG
    RAG_TOP_K: int = 5
    RAG_CHUNK_SIZE: int = 1000
    RAG_CHUNK_OVERLAP: int = 100

    # Escalation defaults — companies can override these in their admin settings
    # Set low so casual uncertainty does NOT escalate; only repeated failures do
    ESCALATION_CONFIDENCE_THRESHOLD: float = 0.30
    ESCALATION_MAX_ATTEMPTS: int = 3

    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        extra = "ignore"


settings = Settings()
