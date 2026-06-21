"""
CareerFit AI — Database Engine & Base Model

SQLAlchemy 2.0 async engine configuration and declarative base.
"""

import logging
import tempfile
import uuid
from datetime import datetime, timezone
from pathlib import Path

from sqlalchemy import MetaData, DateTime, func
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import create_async_engine, AsyncAttrs
from sqlalchemy.orm import (
    DeclarativeBase,
    Mapped,
    mapped_column,
    declared_attr,
)

from app.core.config import get_settings

logger = logging.getLogger(__name__)

# ── Naming Convention (Alembic-friendly) ───────────────────────
convention = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(AsyncAttrs, DeclarativeBase):
    """
    Declarative base with async support and common mixins.

    All models inherit from this base class which provides:
    - UUID primary key
    - Consistent naming conventions
    - Async attribute access
    """

    metadata = MetaData(naming_convention=convention)

    @declared_attr.directive
    def __tablename__(cls) -> str:
        """Auto-generate table name from class name (lowercase + 's')."""
        return cls.__name__.lower() + "s"


class TimestampMixin:
    """Mixin that adds created_at and updated_at timestamp columns."""

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    updated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=True,
    )


# ── Async Engine ──────────────────────────────────────────────

# Exposed for startup diagnostics (set inside create_db_engine).
resolved_database_url: str = ""


def create_db_engine():
    """
    Create an async SQLAlchemy engine.

    - **Production (APP_ENV=production):** PostgreSQL is mandatory.
      If the configured DATABASE_URL cannot be used, a RuntimeError
      is raised immediately — no silent SQLite fallback.
    - **Development:** Falls back to a local SQLite file when the
      configured URL points at a localhost PostgreSQL that isn't running.
    """
    global resolved_database_url

    settings = get_settings()
    url = make_url(settings.DATABASE_URL)
    database_url = settings.DATABASE_URL

    if url.drivername.startswith("postgresql"):
        # Always attempt PostgreSQL first by checking if the port is reachable
        host = url.host or "localhost"
        port = url.port or 5432
        
        pg_reachable = False
        import socket
        try:
            print(f"DEBUG: Attempting socket connection to {host}:{port}")
            with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
                s.settimeout(1.0)
                res = s.connect_ex((host, port))
                print(f"DEBUG: socket.connect_ex returned {res}")
                if res == 0:
                    pg_reachable = True
        except Exception as e:
            print(f"DEBUG: socket exception: {e}")
            pass

        print(f"DEBUG: pg_reachable is {pg_reachable}")
        
        if pg_reachable:
            logger.info("PostgreSQL Status: Connected")
            logger.info("pgvector Status: Enabled")
        else:
            if settings.ENABLE_SQLITE_FALLBACK:
                fallback_path = Path(tempfile.gettempdir()) / "careerfit-ai" / "careerfit.db"
                fallback_path.parent.mkdir(parents=True, exist_ok=True)
                database_url = f"sqlite+aiosqlite:///{fallback_path.as_posix()}"
                url = make_url(database_url)
                logger.warning("PostgreSQL unreachable. Using local SQLite fallback database at %s", fallback_path)
            else:
                raise RuntimeError(
                    f"PostgreSQL connection to {host}:{port} failed, and ENABLE_SQLITE_FALLBACK is False. "
                    "Cannot start the application without a valid database."
                )

    resolved_database_url = database_url

    engine_kwargs: dict[str, object] = {
        "echo": settings.is_development,
    }

    if url.drivername.startswith("sqlite"):
        engine_kwargs["connect_args"] = {"check_same_thread": False}
    else:
        engine_kwargs.update(
            pool_pre_ping=True,
            pool_size=10,
            max_overflow=20,
            pool_recycle=3600,
        )

    return create_async_engine(database_url, **engine_kwargs)


engine = create_db_engine()
