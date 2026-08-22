"""Unit tests for DiagnosticService and returning learner detection."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.diagnostic import DiagnosticService
from app.learner.events import LearningEventType
from app.learner.models import User
from app.learner.repository import UserRepository
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_detect_new_vs_returning_learner(db_session: AsyncSession):
    """Test return detection distinguishes brand new vs returning learners."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)
    learner_service = LearnerService(db_session)
    diag_service = DiagnosticService(db_session)

    course = await course_repo.create(Course(name="Diag Course", slug="diag-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Diag Topic", slug="diag-topic")
    )
    await concept_repo.create(Concept(topic_id=topic.id, name="Diag Concept", slug="diag-concept"))
    new_user = await user_repo.create(User(username="brand_new_user", display_name="New User"))
    returning_user = await user_repo.create(
        User(username="returning_user", display_name="Returning User")
    )
    await db_session.commit()

    # 1. Brand new user -> is_returning is False
    profile_new = await diag_service.detect_returning_learner(new_user.id, course.id)
    assert profile_new.is_returning is False
    assert profile_new.is_diagnostic_recommended is False

    # 2. Returning user with an event -> is_returning is True
    await learner_service.log_event(
        user_id=returning_user.id,
        event_type=LearningEventType.COURSE_STARTED,
        course_id=course.id,
    )
    await db_session.commit()

    profile_returning = await diag_service.detect_returning_learner(returning_user.id, course.id)
    assert profile_returning.is_returning is True


@pytest.mark.asyncio
async def test_detect_weak_concepts_triggers_diagnostic(db_session: AsyncSession):
    """Test that weak concepts trigger diagnostic recommendation."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)
    learner_service = LearnerService(db_session)
    diag_service = DiagnosticService(db_session)

    course = await course_repo.create(Course(name="Diag Course 2", slug="diag-course-2"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Diag Topic 2", slug="diag-topic-2")
    )
    concept = await concept_repo.create(
        Concept(topic_id=topic.id, name="Weak Concept", slug="weak-con")
    )
    user = await user_repo.create(User(username="weak_learner", display_name="Weak Learner"))
    await db_session.commit()

    # Record incorrect answer (mastery < 0.60, attempts > 0)
    await learner_service.record_evidence(
        user_id=user.id,
        concept_id=concept.id,
        is_correct=False,
        difficulty=0.5,
        course_id=course.id,
    )
    await db_session.commit()

    profile = await diag_service.detect_returning_learner(user.id, course.id)
    assert profile.is_returning is True
    assert concept.id in profile.weak_concept_ids
    assert profile.is_diagnostic_recommended is True
    assert "weak concepts" in profile.diagnostic_reason
