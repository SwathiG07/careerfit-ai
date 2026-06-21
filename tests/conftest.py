"""
CareerFit AI — Pytest Configuration & Fixtures

Provides:
- Async test client with in-memory SQLite (no PostgreSQL needed for unit tests)
- Mock services for Gemini and SentenceTransformers
- Test data factories
"""

import asyncio
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock, patch
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

from app.main import app
from app.db.database import Base
from app.db.session import get_db

# ── Event Loop ────────────────────────────────────────────────
@pytest.fixture(scope="session")
def event_loop():
    """Create a single event loop for the entire test session."""
    loop = asyncio.new_event_loop()
    yield loop
    loop.close()


# ── In-Memory SQLite Database ────────────────────────────────
TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"


@pytest_asyncio.fixture(scope="function")
async def test_db():
    """
    Create a fresh in-memory SQLite database for each test.

    Note: pgvector is not available in SQLite, so Vector columns
    are not created — tests that require vector operations should
    use mocks.
    """
    engine = create_async_engine(TEST_DATABASE_URL, echo=False)

    # Create tables (excluding pgvector columns for SQLite compat)
    async with engine.begin() as conn:
        # Use simple text columns instead of Vector for SQLite
        await conn.run_sync(Base.metadata.create_all)

    session_factory = async_sessionmaker(
        engine, class_=AsyncSession, expire_on_commit=False
    )

    async with session_factory() as session:
        yield session

    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
    await engine.dispose()


# ── Test HTTP Client ──────────────────────────────────────────
@pytest_asyncio.fixture(scope="function")
async def client(test_db):
    """
    Async HTTP test client with DB session override.
    No real database or Gemini API needed.
    """
    async def override_get_db():
        yield test_db

    app.dependency_overrides[get_db] = override_get_db

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac

    app.dependency_overrides.clear()


# ── Mock Services ─────────────────────────────────────────────
@pytest.fixture
def mock_embedding_service():
    """Mock embedding service returning a fixed 384-dim vector."""
    service = MagicMock()
    service.generate_embedding = AsyncMock(
        return_value=[0.1] * 384
    )
    service.generate_embeddings_batch = AsyncMock(
        return_value=[[0.1] * 384]
    )
    service.dimension = 384
    return service


@pytest.fixture
def mock_pdf_parser():
    """Mock PDF parser returning fixture resume data."""
    service = MagicMock()
    service.extract_text = MagicMock(return_value=SAMPLE_RESUME_TEXT)
    service.parse_structured = AsyncMock(return_value=SAMPLE_PARSED_DATA)
    return service


@pytest.fixture
def mock_gemini():
    """Mock Gemini API to avoid real API calls in tests."""
    with patch("google.generativeai.GenerativeModel") as mock:
        instance = MagicMock()
        instance.generate_content = MagicMock(
            return_value=MagicMock(text='{"skills": ["Python", "FastAPI"]}')
        )
        mock.return_value = instance
        yield mock


# ── Test Data ─────────────────────────────────────────────────
SAMPLE_RESUME_TEXT = """
Jane Doe
jane.doe@example.com
+1-555-123-4567

PROFESSIONAL SUMMARY
Experienced Python developer with 5+ years building scalable APIs
and data pipelines using FastAPI, PostgreSQL, and Docker.

SKILLS
Python, FastAPI, PostgreSQL, Docker, Kubernetes, SQLAlchemy, Redis,
REST APIs, Git, Linux, pytest, CI/CD

EXPERIENCE
Senior Backend Engineer | TechCorp | Jan 2021 - Present
- Built microservices handling 1M+ daily requests
- Migrated monolith to Docker/Kubernetes

Backend Developer | StartupXYZ | Jun 2019 - Dec 2020
- Developed REST APIs with Django and PostgreSQL

EDUCATION
BSc Computer Science | State University | 2019
"""

SAMPLE_PARSED_DATA = {
    "name": "Jane Doe",
    "email": "jane.doe@example.com",
    "phone": "+1-555-123-4567",
    "summary": "Experienced Python developer with 5+ years building scalable APIs.",
    "skills": ["Python", "FastAPI", "PostgreSQL", "Docker", "Kubernetes", "SQLAlchemy"],
    "experience": [
        {
            "company": "TechCorp",
            "title": "Senior Backend Engineer",
            "duration": "Jan 2021 - Present",
            "description": "Built microservices handling 1M+ daily requests",
        }
    ],
    "education": [
        {
            "institution": "State University",
            "degree": "BSc Computer Science",
            "year": "2019",
        }
    ],
    "certifications": [],
}

SAMPLE_JOB_DESCRIPTION = """
Senior Backend Engineer

We are looking for a Senior Backend Engineer with:
- 5+ years of Python experience
- Strong expertise in FastAPI and REST API design
- Experience with PostgreSQL and Redis
- Proficiency with Docker and Kubernetes
- Knowledge of CI/CD pipelines and GitHub Actions
- Experience with machine learning APIs (nice to have)
- Strong communication skills and team collaboration
"""
