"""
CareerFit AI — FastAPI Application Entry Point

Initializes the app with:
- Lifespan context (DB connection, pgvector, model preload)
- CORS middleware
- Registered routers
"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from app.core.config import get_settings
from app.core.security import CORS_CONFIG
from app.db.database import Base, engine
from app.db.vector import ensure_pgvector_extension
from app.routers import health, resumes, analysis, roles, studio, interview, report
from app.services.retrieval_engine import RoleRetrievalEngine
import time

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger(__name__)
settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan manager.

    Startup:
    - Verifies database connectivity (hard failure in production)
    - Ensures pgvector extension exists in PostgreSQL
    - Pre-loads the SentenceTransformer model (avoids cold start on first request)

    Shutdown:
    - Disposes the DB engine connection pool
    """
    from app.db.database import resolved_database_url
    from sqlalchemy.engine import make_url

    # ── Startup ───────────────────────────────────────────────
    logger.info("🚀 CareerFit AI starting up...")
    logger.info("Environment: %s", settings.APP_ENV)

    # ── Database Verification ─────────────────────────────────
    resolved_url = make_url(resolved_database_url)
    db_driver = resolved_url.drivername
    is_postgres = db_driver.startswith("postgresql")
    pg_status = "not_applicable"
    pgvector_status = "not_applicable"

    if is_postgres:
        # Attempt a real connection to PostgreSQL
        try:
            async with engine.begin() as conn:
                await conn.execute(text("SELECT 1"))
            pg_status = "connected"
            logger.info("✅ PostgreSQL connection verified.")
        except Exception as e:
            pg_status = f"failed: {e}"
            if settings.APP_ENV == "production":
                logger.critical(
                    "🔴 FATAL: PostgreSQL connection failed in production: %s", e
                )
                raise RuntimeError(
                    f"Production startup aborted — PostgreSQL is unreachable: {e}"
                ) from e
            else:
                logger.warning("⚠️  PostgreSQL connection failed (dev mode, continuing): %s", e)

        # pgvector extension no longer required since we are storing embeddings as JSON
        pgvector_status = "skipped (pgvector removed; using JSON storage)"
        logger.info("✅ pgvector checks skipped (using JSON storage).")
    else:
        pg_status = "skipped (using SQLite fallback)"
        pgvector_status = "skipped (SQLite — no pgvector)"
        logger.info("Using non-PostgreSQL database; pgvector checks skipped.")

    # ── Verification Report ───────────────────────────────────
    logger.info("=" * 60)
    logger.info("  DATABASE VERIFICATION REPORT")
    logger.info("=" * 60)
    logger.info("  APP_ENV            : %s", settings.APP_ENV)
    logger.info("  Database Driver    : %s", db_driver)
    logger.info("  Database Host      : %s", resolved_url.host or "n/a")
    logger.info("  Database Name      : %s", resolved_url.database or "n/a")
    logger.info("  PostgreSQL Status  : %s", pg_status)
    logger.info("  pgvector Status    : %s", pgvector_status)
    logger.info("=" * 60)

    # Ensure tables exist
    try:
        async with engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Database schema ensured.")
    except Exception as e:
        if settings.APP_ENV == "production":
            raise RuntimeError(
                f"Production startup aborted — schema creation failed: {e}"
            ) from e
        logger.warning("⚠️  Database schema creation failed: %s", e)

    # Initialize ChromaDB Knowledge Base
    try:
        logger.info("Checking ChromaDB Knowledge Base...")
        t0 = time.time()
        retrieval_engine = RoleRetrievalEngine()
        doc_count = retrieval_engine.collection.count()
        if doc_count == 0:
            logger.info("ChromaDB collection is empty. Building index...")
            doc_count = retrieval_engine.build_index()
            t1 = time.time()
            logger.info("✅ ChromaDB initialized with %d documents in %.2f seconds.", doc_count, t1 - t0)
        else:
            logger.info("✅ ChromaDB ready. Contains %d documents. (Skipped rebuild)", doc_count)
    except Exception as e:
        logger.error("⚠️  ChromaDB initialization failed: %s", e)

    logger.info("Embedding service will load lazily at request time.")

    logger.info("🎉 CareerFit AI is ready to serve requests.")

    yield  # ── Application Running ─────────────────────────────

    # ── Shutdown ──────────────────────────────────────────────
    logger.info("🛑 CareerFit AI shutting down...")
    await engine.dispose()
    logger.info("🔌 Database engine disposed.")


# ── FastAPI Application ────────────────────────────────────────
app = FastAPI(
    title=settings.APP_NAME,
    description=(
        "AI-powered resume intelligence platform. "
        "Upload resumes, match against job descriptions, detect skill gaps, "
        "and get personalized 90-day learning roadmaps."
    ),
    version=settings.APP_VERSION,
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan,
)

# ── CORS Middleware ────────────────────────────────────────────
app.add_middleware(CORSMiddleware, **CORS_CONFIG)

# ── Routers ───────────────────────────────────────────────────
app.include_router(health.router, tags=["Health"])
app.include_router(resumes.router, tags=["Resumes"])
app.include_router(analysis.router, tags=["Analysis"])
app.include_router(roles.router, tags=["Roles"])
app.include_router(studio.router, prefix="/studio", tags=["Studio"])
app.include_router(interview.router, prefix="/interview", tags=["Interview"])
app.include_router(report.router, prefix="/report", tags=["Report"])
