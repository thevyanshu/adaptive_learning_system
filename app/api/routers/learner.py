"""Learner progress, state, and diagnostic endpoints."""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.learner.diagnostic import DiagnosticService, ReturningLearnerProfile
from app.learner.schemas import LearnerCourseProgressSchema
from app.learner.service import LearnerService

router = APIRouter(prefix="/learner", tags=["Learner State"])


@router.get("/{user_id}/progress/{course_id}", response_model=LearnerCourseProgressSchema)
async def get_learner_progress(
    user_id: str,
    course_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> LearnerCourseProgressSchema:
    """Retrieve full course concept mastery matrix and overall proficiency."""
    svc = LearnerService(session)
    return await svc.get_learner_course_progress(user_id=user_id, course_id=course_id)


@router.get("/{user_id}/diagnostic/{course_id}", response_model=ReturningLearnerProfile)
async def check_diagnostic_status(
    user_id: str,
    course_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> ReturningLearnerProfile:
    """Check returning learner status, decay gap, and diagnostic recommendations."""
    diag_svc = DiagnosticService(session)
    return await diag_svc.detect_returning_learner(user_id=user_id, course_id=course_id)
