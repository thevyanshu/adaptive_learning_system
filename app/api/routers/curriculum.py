"""Curriculum, courses, concepts, and recommendation endpoints."""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.recommender import ConceptRecommender, RecommendationReasonSchema
from app.curriculum.repository import CourseRepository
from app.curriculum.schemas import CourseResponseSchema
from app.db.session import get_db_session

router = APIRouter(prefix="/curriculum", tags=["Curriculum"])


@router.get("/courses", response_model=list[CourseResponseSchema])
async def list_courses(
    session: AsyncSession = Depends(get_db_session),
) -> list[CourseResponseSchema]:
    """List all available courses with topics and concepts."""
    repo = CourseRepository(session)
    courses = await repo.list_all()
    return [CourseResponseSchema.model_validate(c) for c in courses]


@router.get("/courses/{course_id}", response_model=CourseResponseSchema)
async def get_course(
    course_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> CourseResponseSchema:
    """Retrieve full course structure with topics, concepts, and prerequisites."""
    repo = CourseRepository(session)
    course = await repo.get_by_id(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found")
    return CourseResponseSchema.model_validate(course)


@router.get(
    "/courses/{course_id}/recommendations",
    response_model=list[RecommendationReasonSchema],
)
async def get_recommendations(
    course_id: str,
    user_id: str,
    limit: int = 5,
    session: AsyncSession = Depends(get_db_session),
) -> list[RecommendationReasonSchema]:
    """Compute and return ranked concept recommendations with explainable decision justifications."""
    recommender = ConceptRecommender(session)
    return await recommender.recommend_concepts(user_id=user_id, course_id=course_id, limit=limit)
