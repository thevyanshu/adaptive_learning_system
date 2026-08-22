"""Unit tests for MisconceptionService and misconception tracking (V1.6)."""

from unittest.mock import AsyncMock

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.misconceptions import MisconceptionDiagnosis, MisconceptionService
from app.learner.models import User
from app.learner.repository import UserRepository
from app.llm.client import GroqLLMService


@pytest.mark.asyncio
async def test_diagnose_and_record_misconception(db_session: AsyncSession):
    """Test diagnosing an incorrect answer and recording the misconception."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)

    course = await course_repo.create(Course(name="Misc Course", slug="misc-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Misc Topic", slug="misc-topic")
    )
    concept = await concept_repo.create(
        Concept(topic_id=topic.id, name="Variables", slug="var-misc")
    )
    user = await user_repo.create(User(username="misc_user", display_name="Misc User"))
    await db_session.commit()

    # Mock LLM service to return structured diagnosis
    mock_llm = AsyncMock(spec=GroqLLMService)
    mock_llm.generate_structured.return_value = MisconceptionDiagnosis(
        misconception_tag="mental_model_error",
        description="Student believes variables contain values rather than referencing memory addresses.",
        confidence=0.90,
        remediation_hint="Clarify Python memory pointers vs value containers.",
    )

    service = MisconceptionService(db_session, llm_service=mock_llm)

    record = await service.diagnose_and_record(
        user_id=user.id,
        concept_id=concept.id,
        question_prompt="Are variables value boxes or pointers?",
        student_answer="They are boxes holding values inside them.",
        correct_answer="They are pointers referencing objects in memory.",
    )

    assert record is not None
    assert record.misconception_tag == "mental_model_error"
    assert record.occurrence_count == 1
    assert record.is_resolved is False

    # Repeating the mistake increments occurrence count
    rec2 = await service.diagnose_and_record(
        user_id=user.id,
        concept_id=concept.id,
        question_prompt="Explain variable assignment.",
        student_answer="Copies box contents.",
        correct_answer="Binds name to existing object.",
    )
    assert rec2.occurrence_count == 2

    # Resolving misconception
    resolved = await service.resolve_misconception(user.id, concept.id, "mental_model_error")
    assert resolved is True
    unresolved = await service.list_unresolved(user.id, concept.id)
    assert len(unresolved) == 0
