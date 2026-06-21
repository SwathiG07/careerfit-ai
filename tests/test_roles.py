"""
Tests for Roles Router endpoints: GET /roles/search and GET /roles/resolve.
"""

import pytest
from httpx import AsyncClient
from unittest.mock import patch, MagicMock


@pytest.mark.asyncio
async def test_search_roles(client: AsyncClient):
    """Verify that roles search returns a list of roles."""
    with patch("app.routers.roles.get_role_retrieval_engine") as mock_get_engine:
        mock_engine = MagicMock()
        mock_engine.search_career_goal.return_value = [
            {"role_name": "Generative AI Engineer", "similarity_score": 0.85, "skills": "Python, LLMs, PyTorch", "certifications": "None", "source": "KB"}
        ]
        mock_get_engine.return_value = mock_engine

        response = await client.get("/roles/search", params={"query": "AI developer", "mode": "career_goal", "top_k": 5})
        assert response.status_code == 200
        data = response.json()
        assert isinstance(data, list)
        assert len(data) == 1
        assert data[0]["role_name"] == "Generative AI Engineer"


@pytest.mark.asyncio
async def test_resolve_role_exact_match(client: AsyncClient):
    """Verify that roles resolution returns resolved=True for an exact match."""
    with patch("app.routers.roles.get_role_retrieval_engine") as mock_get_engine:
        mock_engine = MagicMock()
        mock_engine.search_career_goal.return_value = [
            {"role_name": "Generative AI Engineer", "similarity_score": 0.9999, "skills": "Python, LLMs, PyTorch", "certifications": "None", "source": "KB"}
        ]
        mock_get_engine.return_value = mock_engine

        response = await client.get("/roles/resolve", params={"query": "Generative AI Engineer"})
        assert response.status_code == 200
        data = response.json()
        assert data["resolved"] is True
        assert data["exact_match"] is not None
        assert data["exact_match"]["role_name"] == "Generative AI Engineer"


@pytest.mark.asyncio
async def test_resolve_role_close_match(client: AsyncClient):
    """Verify that roles resolution returns resolved=False and closest_roles for a semantic/close match."""
    with patch("app.routers.roles.get_role_retrieval_engine") as mock_get_engine:
        mock_engine = MagicMock()
        mock_engine.search_career_goal.return_value = [
            {"role_name": "Generative AI Engineer", "similarity_score": 0.75, "skills": "Python, LLMs, PyTorch", "certifications": "None", "source": "KB"}
        ]
        mock_get_engine.return_value = mock_engine

        response = await client.get("/roles/resolve", params={"query": "GenAI Developer"})
        assert response.status_code == 200
        data = response.json()
        assert data["resolved"] is False
        assert data["exact_match"] is None
        assert len(data["closest_roles"]) == 1
        assert data["closest_roles"][0]["role_name"] == "Generative AI Engineer"
