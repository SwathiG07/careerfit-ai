"""
Tests for the analysis creation and retrieval endpoints.
"""

import uuid
import pytest
from httpx import AsyncClient
from unittest.mock import AsyncMock, MagicMock, patch


SAMPLE_JD = (
    "Senior Backend Engineer needed with Python, FastAPI, PostgreSQL, "
    "Docker experience and 5+ years building scalable REST APIs."
)


@pytest.mark.asyncio
async def test_create_analysis_missing_resume_id(client: AsyncClient):
    """POST /analysis without resume_id should return 422."""
    response = await client.post("/analysis", json={"job_description": SAMPLE_JD})
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_analysis_short_jd(client: AsyncClient):
    """POST /analysis with JD < 50 chars should return 422."""
    response = await client.post(
        "/analysis",
        json={"resume_id": str(uuid.uuid4()), "job_description": "Short JD"},
    )
    assert response.status_code == 422


@pytest.mark.asyncio
async def test_create_analysis_nonexistent_resume(client: AsyncClient):
    """POST /analysis with unknown resume_id should return 404."""
    fake_id = str(uuid.uuid4())
    with patch(
        "app.routers.analysis.get_analysis_service"
    ) as mock_factory:
        mock_service = MagicMock()
        mock_service.run_analysis = AsyncMock(
            side_effect=ValueError(f"Resume {fake_id} not found.")
        )
        mock_factory.return_value = mock_service

        response = await client.post(
            "/analysis",
            json={"resume_id": fake_id, "job_description": SAMPLE_JD},
        )

    assert response.status_code == 404
    assert "not found" in response.json()["detail"].lower()


@pytest.mark.asyncio
async def test_get_analysis_not_found(client: AsyncClient):
    """GET /analysis/{id} for unknown ID should return 404."""
    fake_id = str(uuid.uuid4())
    with patch(
        "app.routers.analysis.get_analysis_service"
    ) as mock_factory:
        mock_service = MagicMock()
        mock_service.get_analysis = AsyncMock(return_value=None)
        mock_factory.return_value = mock_service

        response = await client.get(f"/analysis/{fake_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_get_candidate_analyses_returns_list(client: AsyncClient):
    """GET /candidates/{id}/analyses should return a list."""
    fake_candidate_id = str(uuid.uuid4())
    with patch(
        "app.routers.analysis.get_analysis_service"
    ) as mock_factory:
        mock_service = MagicMock()
        mock_service.get_candidate_analyses = AsyncMock(return_value=[])
        mock_factory.return_value = mock_service

        response = await client.get(
            f"/candidates/{fake_candidate_id}/analyses"
        )

    assert response.status_code == 200
    assert response.json() == []


@pytest.mark.asyncio
async def test_create_analysis_success(client: AsyncClient):
    """POST /analysis should return 201 with complete analysis response."""
    resume_id = str(uuid.uuid4())
    candidate_id = str(uuid.uuid4())
    analysis_id = str(uuid.uuid4())

    from app.schemas.analysis import (
        AnalysisResponse, SkillGap, LearningRoadmap, RoadmapWeek
    )
    import datetime

    mock_response = AnalysisResponse(
        id=uuid.UUID(analysis_id),
        resume_id=uuid.UUID(resume_id),
        candidate_id=uuid.UUID(candidate_id),
        job_description=SAMPLE_JD,
        similarity_score=72.5,
        skill_gaps=[
            SkillGap(
                skill="Kubernetes",
                priority="high",
                description="Mentioned in JD",
                resources=["https://kubernetes.io/docs/"],
            )
        ],
        learning_roadmap=LearningRoadmap(
            title="90-Day Plan",
            summary="A focused learning plan",
            weeks=[
                RoadmapWeek(
                    week=i,
                    focus=f"Week {i} focus",
                    tasks=["Task 1", "Task 2"],
                    resources=["https://resource.com"],
                    milestone=f"Week {i} milestone",
                )
                for i in range(1, 13)
            ],
        ),
        matched_skills=["Python", "FastAPI", "PostgreSQL"],
        status="completed",
        created_at=datetime.datetime.now(datetime.timezone.utc),
    )

    with patch("app.routers.analysis.get_analysis_service") as mock_factory:
        mock_service = MagicMock()
        mock_service.run_analysis = AsyncMock(return_value=mock_response)
        mock_factory.return_value = mock_service

        response = await client.post(
            "/analysis",
            json={"resume_id": resume_id, "job_description": SAMPLE_JD},
        )

    assert response.status_code == 201
    data = response.json()
    assert data["similarity_score"] == 72.5
    assert data["status"] == "completed"
    assert len(data["matched_skills"]) == 3
    assert len(data["skill_gaps"]) == 1
    assert len(data["learning_roadmap"]["weeks"]) == 12


@pytest.mark.asyncio
async def test_analysis_service_extracts_job_title():
    """_extract_job_title should return the first short line."""
    from app.services.analysis_service import AnalysisService
    jd = "Senior Python Engineer\n\nWe are looking for a backend engineer..."
    title = AnalysisService._extract_job_title(jd)
    assert title == "Senior Python Engineer"


@pytest.mark.asyncio
async def test_analysis_service_fallback_job_title():
    """_extract_job_title should return fallback for long first line."""
    from app.services.analysis_service import AnalysisService
    jd = "This is a very long first line that goes on and on and contains way more than 100 characters total for sure absolutely yes indeed it does.\n\nWe need a Python dev."
    title = AnalysisService._extract_job_title(jd)
    assert title == "the target role"
