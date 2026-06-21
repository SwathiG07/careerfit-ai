"""
CareerFit AI — pgvector Extension Setup

Ensures the pgvector extension is installed in PostgreSQL
before any vector operations are attempted.
"""

import logging

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncEngine

logger = logging.getLogger(__name__)


async def ensure_pgvector_extension(engine: AsyncEngine) -> None:
    """
    Create the pgvector extension if it does not already exist.

    This should be called once during application startup (lifespan).

    Args:
        engine: The async SQLAlchemy engine.
    """
    async with engine.begin() as conn:
        await conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector;"))
        logger.info("pgvector extension ensured.")


async def check_pgvector_available(engine: AsyncEngine) -> bool:
    """
    Check whether the pgvector extension is available in the database.

    Returns:
        True if pgvector is installed and available.
    """
    try:
        async with engine.begin() as conn:
            result = await conn.execute(
                text(
                    "SELECT EXISTS("
                    "  SELECT 1 FROM pg_extension WHERE extname = 'vector'"
                    ");"
                )
            )
            row = result.scalar()
            return bool(row)
    except Exception as e:
        logger.warning("pgvector availability check failed: %s", e)
        return False
