import pytest
from httpx import AsyncClient
from unittest.mock import patch

@pytest.mark.asyncio
async def test_health_endpoint_returns_200(async_client: AsyncClient):
    with patch("app.api.v1.health.health_check", return_value=True):
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 200

@pytest.mark.asyncio
async def test_health_response_has_required_fields(async_client: AsyncClient):
    with patch("app.api.v1.health.health_check", return_value=True):
        response = await async_client.get("/api/v1/health")
        data = response.json()
        assert "status" in data
        assert "version" in data
        assert "timestamp" in data
        assert "environment" in data
        assert "database" in data

@pytest.mark.asyncio
async def test_health_status_value(async_client: AsyncClient):
    with patch("app.api.v1.health.health_check", return_value=True):
        response = await async_client.get("/api/v1/health")
        data = response.json()
        assert data["status"] == "healthy"
    
    with patch("app.api.v1.health.health_check", return_value=False):
        response = await async_client.get("/api/v1/health")
        assert response.status_code == 503
        data = response.json()
        assert data["status"] == "degraded"
        assert data["database"] == "unreachable"
