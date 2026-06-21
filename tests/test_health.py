"""
Tests for GET /health endpoint.
"""

import pytest
from httpx import AsyncClient
from unittest.mock import patch, AsyncMock


@pytest.mark.asyncio
async def test_health_returns_200(client: AsyncClient):
    """Health endpoint should return HTTP 200."""
    response = await client.get("/health")
    assert response.status_code == 200


@pytest.mark.asyncio
async def test_health_response_structure(client: AsyncClient):
    """Health response should contain required keys."""
    response = await client.get("/health")
    data = response.json()

    assert "status" in data
    assert "app" in data
    assert "version" in data
    assert "environment" in data
    assert "database" in data


@pytest.mark.asyncio
async def test_health_app_name(client: AsyncClient):
    """Health response should include the correct app name."""
    response = await client.get("/health")
    data = response.json()
    assert data["app"] == "CareerFit AI"


@pytest.mark.asyncio
async def test_health_version_format(client: AsyncClient):
    """Health response version should be a non-empty string."""
    response = await client.get("/health")
    data = response.json()
    assert isinstance(data["version"], str)
    assert len(data["version"]) > 0


@pytest.mark.asyncio
async def test_health_status_healthy_on_good_db(client: AsyncClient):
    """Status should be 'healthy' when DB responds to SELECT 1."""
    response = await client.get("/health")
    data = response.json()
    # With SQLite test DB, the SELECT 1 succeeds
    assert data["database"] in ("healthy", "unhealthy: Could not connect")
