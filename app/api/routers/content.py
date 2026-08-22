"""Pedagogical content and lesson generation API router."""

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.content.service import ContentService, LearnerTeachingContext, StructuredLessonSchema, TeachingStrategy
from app.curriculum.repository import ConceptRepository
from app.db.session import get_db_session
from app.learner.misconceptions import MisconceptionService
from app.learner.repository import UserConceptStateRepository

router = APIRouter(prefix="/content", tags=["Pedagogical Content"])


class LessonRequestSchema(BaseModel):
    user_id: str
    concept_id: str
    strategy_override: TeachingStrategy | None = None


@router.post("/lesson", response_model=StructuredLessonSchema)
async def get_personalized_lesson(
    data: LessonRequestSchema,
    session: AsyncSession = Depends(get_db_session),
) -> StructuredLessonSchema:
    """Generate or retrieve a rich personalized lesson for a learner and concept."""
    concept_repo = ConceptRepository(session)
    concept = await concept_repo.get_by_id(data.concept_id)
    if not concept:
        raise HTTPException(status_code=404, detail="Concept not found")

    state_repo = UserConceptStateRepository(session)
    misc_svc = MisconceptionService(session)

    c_state = await state_repo.get_by_user_and_concept(data.user_id, data.concept_id)
    active_misconceptions = await misc_svc.list_unresolved(data.user_id, data.concept_id)

    context = LearnerTeachingContext(
        concept_name=concept.name,
        concept_description=concept.description or f"Key programming concept: {concept.name}",
        overall_mastery=c_state.mastery if c_state else 0.0,
        recall_mastery=c_state.recall_mastery if c_state else 0.0,
        application_mastery=c_state.application_mastery if c_state else 0.0,
        confidence=c_state.confidence if c_state else 0.5,
        active_misconceptions=[m.description for m in active_misconceptions],
        preferred_strategy=data.strategy_override,
    )

    svc = ContentService()
    return await svc.generate_personalized_lesson(context)
