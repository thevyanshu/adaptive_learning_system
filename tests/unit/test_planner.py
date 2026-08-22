"""Unit tests for learning session planner and budgeting (V3.1 & V3.2)."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.service import CurriculumService
from app.learner.models import User
from app.learner.planner import SessionPlannerService
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_session_planner_respects_time_budget(db_session: AsyncSession):
    """Test that SessionPlannerService creates planned activities fitting within time budget."""
    curr_service = CurriculumService(db_session)
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")

    user_repo = UserRepository(db_session)
    user = await user_repo.create(User(username="plan_user", display_name="Plan User"))
    await db_session.commit()

    planner = SessionPlannerService(db_session)

    # 1. Plan a 15-minute session
    session_15m = await planner.create_session_plan(
        user_id=user.id,
        course_id=course.id,
        time_budget_minutes=15,
    )
    assert session_15m is not None
    assert session_15m.time_budget_minutes == 15
    assert len(session_15m.planned_activities) > 0
    total_planned_time = sum(
        a["estimated_duration_minutes"] for a in session_15m.planned_activities
    )
    assert total_planned_time <= 15

    # 3. Test changing time budget creates a new plan matching the new budget
    session_30m = await planner.create_session_plan(
        user_id=user.id,
        course_id=course.id,
        time_budget_minutes=30,
    )
    assert session_30m is not None
    assert session_30m.time_budget_minutes == 30
    assert session_30m.id != session_15m.id
    total_30m_time = sum(
        a["estimated_duration_minutes"] for a in session_30m.planned_activities
    )
    assert total_30m_time <= 30
