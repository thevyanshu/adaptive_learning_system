"""Unit tests for user repository, concept state repository, and learner service."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.models import User
from app.learner.repository import UserConceptStateRepository, UserRepository
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_user_repository_crud(db_session: AsyncSession):
    """Test user creation and lookup."""
    user_repo = UserRepository(db_session)

    user = User(username="divyanshu", display_name="Divyanshu", email="divyanshu@example.com")
    await user_repo.create(user)
    await db_session.commit()

    fetched = await user_repo.get_by_username("divyanshu")
    assert fetched is not None
    assert fetched.display_name == "Divyanshu"
    assert fetched.email == "divyanshu@example.com"


@pytest.mark.asyncio
async def test_user_concept_state_neutral_initialization(db_session: AsyncSession):
    """Test initializing neutral concept state for new user."""
    user_repo = UserRepository(db_session)
    state_repo = UserConceptStateRepository(db_session)
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)

    user = await user_repo.create(User(username="test_learner", display_name="Test"))
    course = await course_repo.create(Course(name="C1", slug="c1"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="T1", slug="t1"))
    concept = await concept_repo.create(
        Concept(topic_id=topic.id, name="Variables", slug="variables")
    )
    await db_session.commit()

    state = await state_repo.get_or_create_neutral(user.id, concept.id)
    assert state.mastery == 0.0
    assert state.confidence == 0.3
    assert state.attempt_count == 0
    assert state.status == "unlearned"


@pytest.mark.asyncio
async def test_learner_service_record_lesson_view(db_session: AsyncSession):
    """Test recording a lesson view sets status to learning and mastery to 0.20."""
    service = LearnerService(db_session)
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)

    user = await service.get_or_create_user("student1", "Student One")
    course = await course_repo.create(Course(name="C2", slug="c2"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="T2", slug="t2"))
    concept = await concept_repo.create(Concept(topic_id=topic.id, name="Loops", slug="loops"))
    await db_session.commit()

    updated_state = await service.record_lesson_view(user.id, concept.id)
    assert updated_state.status == "learning"
    assert updated_state.mastery == 0.20
    assert updated_state.last_learned_at is not None
