"""
CareerFit AI — Application Configuration

Environment-based configuration using Pydantic v2 BaseSettings.
All settings are loaded from environment variables or .env file.
"""

from functools import lru_cache
from pathlib import Path
import tempfile

from pydantic import SecretStr, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application settings with environment-based configuration."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    # ── Database (PostgreSQL + pgvector) ───────────────────────
    POSTGRES_USER: str = "careerfit"
    POSTGRES_PASSWORD: SecretStr = SecretStr("careerfit_secret")
    POSTGRES_DB: str = "careerfit_db"
    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    DATABASE_URL: str = (
        "postgresql+asyncpg://careerfit:careerfit_secret@localhost:5432/careerfit_db"
    )
    ENABLE_SQLITE_FALLBACK: bool = False

    # ── Google Gemini API (Legacy — kept for backward compat) ──
    GEMINI_API_KEY: SecretStr = SecretStr("")
    GEMINI_MODEL: str = "gemini-2.0-flash"
    ENABLE_REMOTE_AI: bool = True
    ENABLE_LOCAL_EMBEDDING_MODEL: bool = False

    # ── Multi-Provider LLM Layer ───────────────────────────────
    LLM_PROVIDER: str = "groq"  # groq | openrouter | gemini | local
    GROQ_API_KEY: SecretStr = SecretStr("")
    GROQ_MODEL: str = "llama-3.3-70b-versatile"
    GROQ_FALLBACK_MODEL: str = "llama-3.1-8b-instant"
    OPENROUTER_API_KEY: SecretStr = SecretStr("")
    OPENROUTER_MODEL: str = "deepseek/deepseek-chat"

    # ── Embedding Model (Local — Free) ─────────────────────────
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384

    # ── Application ────────────────────────────────────────────
    APP_NAME: str = "CareerFit AI"
    APP_VERSION: str = "1.0.0"
    APP_ENV: str = "development"
    UPLOAD_DIR: str = str(Path(tempfile.gettempdir()) / "careerfit-ai" / "uploads")
    MAX_FILE_SIZE_MB: int = 10

    # ── Frontend ───────────────────────────────────────────────
    API_BASE_URL: str = "http://localhost:8000"

    # ── Computed Properties ────────────────────────────────────
    @property
    def max_file_size_bytes(self) -> int:
        """Maximum upload file size in bytes."""
        return self.MAX_FILE_SIZE_MB * 1024 * 1024

    @property
    def upload_path(self) -> Path:
        """Resolved upload directory path."""
        path = Path(self.UPLOAD_DIR)
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def is_development(self) -> bool:
        """Check if running in development mode."""
        return self.APP_ENV == "development"

    @field_validator("DATABASE_URL")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Ensure the database URL uses a supported async driver."""
        if not (
            v.startswith("postgresql+asyncpg://")
            or v.startswith("sqlite+aiosqlite://")
        ):
            raise ValueError(
                "DATABASE_URL must use 'postgresql+asyncpg://' or 'sqlite+aiosqlite://'"
            )
        return v

    @field_validator("EMBEDDING_DIMENSION")
    @classmethod
    def validate_embedding_dimension(cls, v: int) -> int:
        """Ensure embedding dimension is valid."""
        if v not in (384, 512, 768, 1024):
            raise ValueError(
                f"EMBEDDING_DIMENSION must be one of 384, 512, 768, 1024 — got {v}"
            )
        return v


@lru_cache
def get_settings() -> Settings:
    """
    Cached settings singleton.

    Returns the same Settings instance on every call, avoiding
    repeated .env file reads and validation.
    """
    return Settings()
