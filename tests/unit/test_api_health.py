"""Unit tests for FastAPI health and root endpoints."""

import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_api_root_endpoint(async_client: AsyncClient):
    """Test root endpoint returns 200 OK and service metadata."""
    response = await async_client.get("/")
    assert response.status_code == 200
    data = response.json()
    assert data["message"] == "Adaptive Learning Platform API"
    assert data["status"] == "online"


@pytest.mark.asyncio
async def test_api_health_endpoint(async_client: AsyncClient):
    """Test /health and /api/health endpoints."""
    response = await async_client.get("/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] in ("healthy", "degraded")
    assert "database" in data
    assert data["environment"] == "testing"

    response_api = await async_client.get("/api/health")
    assert response_api.status_code == 200
    assert response_api.json()["status"] == data["status"]
