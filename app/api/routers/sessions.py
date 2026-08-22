"""Learning session planning and execution endpoints."""

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.learner.planner import SessionPlannerService, SessionPlanRequestSchema

router = APIRouter(prefix="/sessions", tags=["Learning Sessions"])


class CompleteActivityRequestSchema(BaseModel):
    activity_id: str
    spent_minutes: int = 5


class LearningSessionResponseSchema(BaseModel):
    id: str
    user_id: str
    course_id: str
    time_budget_minutes: int
    used_minutes: int
    planned_activities: list[dict[str, Any]]
    completed_activities: list[dict[str, Any]]
    is_completed: bool


@router.post(
    "/plan", response_model=LearningSessionResponseSchema, status_code=status.HTTP_201_CREATED
)
async def plan_session(
    data: SessionPlanRequestSchema,
    session: AsyncSession = Depends(get_db_session),
) -> LearningSessionResponseSchema:
    """Plan a budgeted learning session optimized for value-per-minute."""
    planner = SessionPlannerService(session)
    learning_session = await planner.create_session_plan(
        user_id=data.user_id,
        course_id=data.course_id,
        time_budget_minutes=data.time_budget_minutes,
    )
    await session.commit()
    return LearningSessionResponseSchema(
        id=learning_session.id,
        user_id=learning_session.user_id,
        course_id=learning_session.course_id,
        time_budget_minutes=learning_session.time_budget_minutes,
        used_minutes=learning_session.used_minutes,
        planned_activities=learning_session.planned_activities,
        completed_activities=learning_session.completed_activities,
        is_completed=learning_session.is_completed,
    )


@router.post("/{session_id}/complete_activity", response_model=LearningSessionResponseSchema)
async def complete_activity(
    session_id: str,
    data: CompleteActivityRequestSchema,
    session: AsyncSession = Depends(get_db_session),
) -> LearningSessionResponseSchema:
    """Complete an activity within a learning session."""
    planner = SessionPlannerService(session)
    updated = await planner.complete_activity(
        session_id=session_id,
        activity_id=data.activity_id,
        spent_minutes=data.spent_minutes,
    )
    if not updated:
        raise HTTPException(status_code=404, detail="Learning session not found")
    await session.commit()
    return LearningSessionResponseSchema(
        id=updated.id,
        user_id=updated.user_id,
        course_id=updated.course_id,
        time_budget_minutes=updated.time_budget_minutes,
        used_minutes=updated.used_minutes,
        planned_activities=updated.planned_activities,
        completed_activities=updated.completed_activities,
        is_completed=updated.is_completed,
    )
