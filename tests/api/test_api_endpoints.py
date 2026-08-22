"""Integration tests for FastAPI REST API endpoints (V3.8)."""

from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.main import app
from app.curriculum.service import CurriculumService
from app.db.session import get_db_session


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.asyncio
async def test_health_check_endpoint():
    """Test /api/health endpoint."""
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/health")
    assert response.status_code == 200
    data = response.json()
    assert data["status"] == "healthy"


@pytest.mark.asyncio
async def test_users_api_flow(db_session: AsyncSession):
    """Test user registration and lookup endpoints."""
    app.dependency_overrides[get_db_session] = lambda: db_session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # Create user
        res_post = await ac.post(
            "/api/users",
            json={"username": "api_user", "display_name": "API Learner"},
        )
        assert res_post.status_code == 201
        user_data = res_post.json()
        assert user_data["username"] == "api_user"

        # Get user
        res_get = await ac.get(f"/api/users/{user_data['id']}")
        assert res_get.status_code == 200
        assert res_get.json()["id"] == user_data["id"]

    app.dependency_overrides.clear()


@pytest.mark.asyncio
async def test_curriculum_and_session_api_flow(db_session: AsyncSession):
    """Test curriculum listing and session planning endpoints."""
    curr_service = CurriculumService(db_session)
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")

    app.dependency_overrides[get_db_session] = lambda: db_session

    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        # 1. List courses
        courses_res = await ac.get("/api/curriculum/courses")
        assert courses_res.status_code == 200
        assert len(courses_res.json()) >= 1

        # 2. Register user
        u_res = await ac.post(
            "/api/users",
            json={"username": "sess_user", "display_name": "Sess User"},
        )
        user_id = u_res.json()["id"]

        # 3. Plan session
        plan_res = await ac.post(
            "/api/sessions/plan",
            json={
                "user_id": user_id,
                "course_id": course.id,
                "time_budget_minutes": 20,
            },
        )
        assert plan_res.status_code == 201
        sess_data = plan_res.json()
        assert sess_data["time_budget_minutes"] == 20
        assert len(sess_data["planned_activities"]) > 0

    app.dependency_overrides.clear()
