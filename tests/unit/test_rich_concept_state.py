"""Unit tests for rich concept state multidimensional mastery fields (V2.1)."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.models import User, UserConceptState
from app.learner.repository import UserConceptStateRepository, UserRepository


@pytest.mark.asyncio
async def test_user_concept_state_rich_fields(db_session: AsyncSession):
    """Test that UserConceptState stores and retrieves multidimensional mastery dimensions."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)
    state_repo = UserConceptStateRepository(db_session)

    course = await course_repo.create(Course(name="Rich Course", slug="rich-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Rich Topic", slug="rich-topic")
    )
    concept = await concept_repo.create(
        Concept(topic_id=topic.id, name="Functions", slug="functions-rich")
    )
    user = await user_repo.create(User(username="rich_learner", display_name="Rich Learner"))
    await db_session.commit()

    state = await state_repo.create(
        UserConceptState(
            user_id=user.id,
            concept_id=concept.id,
            mastery=0.75,
            recall_mastery=0.85,
            application_mastery=0.65,
            analysis_mastery=0.50,
            stability=1.4,
            misconception_count=1,
            status="practicing",
        )
    )
    await db_session.commit()

    fetched = await state_repo.get_by_user_and_concept(user.id, concept.id)
    assert fetched is not None
    assert fetched.overall_mastery == 0.75
    assert fetched.recall_mastery == 0.85
    assert fetched.application_mastery == 0.65
    assert fetched.analysis_mastery == 0.50
    assert fetched.stability == 1.4
    assert fetched.misconception_count == 1
