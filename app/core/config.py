"""
app/core/config.py
──────────────────
Central application configuration.

All settings are read from environment variables (or a .env file via
python-dotenv).  Pydantic's BaseSettings automatically casts types,
validates values, and raises clear errors at startup — before any
request is processed.

Why Pydantic BaseSettings?
• Single source of truth for every tuneable parameter.
• Type-safe: DATABASE_URL must be a string, MAX_FILE_SIZE_MB must be
  an int — wrong values are caught immediately, not buried in runtime.
• Works seamlessly with Docker / docker-compose environment injection.
"""

from __future__ import annotations

import secrets
from functools import lru_cache
from pathlib import Path
from typing import List, Literal

from pydantic import AnyHttpUrl, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Application-wide settings.

    Every attribute maps to an environment variable of the SAME NAME
    (case-insensitive).  Default values are provided for local
    development; production deployments MUST override the security-
    sensitive ones (SECRET_KEY, DATABASE_URL, etc.).
    """

    model_config = SettingsConfigDict(
        env_file=".env",           # Load from .env in working directory
        env_file_encoding="utf-8",
        case_sensitive=False,      # DATABASE_URL == database_url
        extra="ignore",            # Silently ignore unknown env vars
    )

    # ── Application ──────────────────────────────────────────────────────
    APP_NAME: str = "AI Document Q&A System"
    APP_VERSION: str = "1.0.0"
    DEBUG: bool = False
    ENVIRONMENT: Literal["development", "staging", "production"] = "development"
    API_PREFIX: str = "/api/v1"

    # ── Security ─────────────────────────────────────────────────────────
    # WARNING: Never use the default in production.
    SECRET_KEY: str = Field(
        default_factory=lambda: secrets.token_urlsafe(32),
        description="JWT signing key — must be at least 32 random characters",
    )
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    # ── Database ─────────────────────────────────────────────────────────
    DATABASE_URL: str = (
        "postgresql+asyncpg://raguser:ragpassword@localhost:5432/ragdb"
    )
    DATABASE_ECHO: bool = False   # Set True to log every SQL statement

    # ── File Storage ─────────────────────────────────────────────────────
    UPLOAD_DIR: Path = Path("./uploads")
    MAX_FILE_SIZE_MB: int = 50
    ALLOWED_EXTENSIONS: List[str] = ["pdf", "docx", "txt"]

    # ── FAISS Vector Store ───────────────────────────────────────────────
    VECTOR_STORE_DIR: Path = Path("./vector_store_data")
    EMBEDDING_DIMENSION: int = 384  # all-MiniLM-L6-v2 → 384 dims

    # ── Embedding Model ──────────────────────────────────────────────────
    EMBEDDING_MODEL: str = "sentence-transformers/all-MiniLM-L6-v2"
    EMBEDDING_DEVICE: Literal["cpu", "cuda"] = "cpu"

    # ── LLM Configuration ────────────────────────────────────────────────
    LLM_PROVIDER: Literal["huggingface", "openai", "anthropic"] = "huggingface"
    HF_MODEL_NAME: str = "google/flan-t5-base"
    HF_TOKEN: str = ""
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-3.5-turbo"
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = "claude-3-haiku-20240307"

    # ── RAG Pipeline ─────────────────────────────────────────────────────
    CHUNK_SIZE: int = 500          # Characters per chunk
    CHUNK_OVERLAP: int = 50        # Overlap between consecutive chunks
    TOP_K_RESULTS: int = 5         # Number of chunks retrieved per query
    MAX_CONTEXT_LENGTH: int = 2000 # Max chars sent to LLM as context
    SIMILARITY_THRESHOLD: float = 0.3  # Discard chunks below this score

    # ── Rate Limiting ────────────────────────────────────────────────────
    RATE_LIMIT_PER_MINUTE: int = 60
    RATE_LIMIT_CHAT_PER_MINUTE: int = 10

    # ── CORS ─────────────────────────────────────────────────────────────
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:8080",
        "http://localhost",
    ]

    # ── Logging ──────────────────────────────────────────────────────────
    LOG_LEVEL: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    LOG_FORMAT: Literal["json", "text"] = "json"
    LOG_FILE: Path = Path("./logs/app.log")

    # ── Derived / computed properties ────────────────────────────────────
    @property
    def max_file_size_bytes(self) -> int:
        """Convert MB limit to bytes for easy comparison."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def allowed_extensions_set(self) -> set[str]:
        """Return extensions as a lowercase set for O(1) lookup."""
        return {ext.lower().lstrip(".") for ext in self.ALLOWED_EXTENSIONS}

    @property
    def is_development(self) -> bool:
        return self.ENVIRONMENT == "development"

    @property
    def is_production(self) -> bool:
        return self.ENVIRONMENT == "production"

    # ── Validators ───────────────────────────────────────────────────────
    @field_validator("UPLOAD_DIR", "VECTOR_STORE_DIR", "LOG_FILE", mode="before")
    @classmethod
    def _make_path(cls, v: str | Path) -> Path:
        """Ensure Path objects are always Path instances."""
        return Path(v)

    @field_validator("ALLOWED_EXTENSIONS", mode="before")
    @classmethod
    def _parse_extensions(cls, v) -> List[str]:
        """Accept either a list or a comma-separated string."""
        if isinstance(v, str):
            return [ext.strip().lower() for ext in v.split(",")]
        return v

    @field_validator("ALLOWED_ORIGINS", mode="before")
    @classmethod
    def _parse_origins(cls, v) -> List[str]:
        """Accept either a list or a comma-separated string."""
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(",")]
        return v

    @field_validator("CHUNK_OVERLAP")
    @classmethod
    def _chunk_overlap_less_than_size(cls, v: int, info) -> int:
        """Overlap must always be smaller than chunk size."""
        chunk_size = info.data.get("CHUNK_SIZE", 500)
        if v >= chunk_size:
            raise ValueError(
                f"CHUNK_OVERLAP ({v}) must be less than CHUNK_SIZE ({chunk_size})"
            )
        return v


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    """
    Return a cached singleton Settings instance.

    Using @lru_cache means the .env file is read only once, and the same
    object is returned on every call — no repeated disk I/O per request.
    Calling `get_settings.cache_clear()` in tests lets you reload settings
    with different environment variables.
    """
    return Settings()


# ── Module-level convenience alias ───────────────────────────────────────────
# Import this in other modules:  from app.core.config import settings
settings = get_settings()
