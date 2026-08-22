"""Unit tests for LearningEvent models, enum definitions, and repository queries."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.learner.events import LearningEventType
from app.learner.models import User
from app.learner.repository import LearningEventRepository, UserRepository
from app.learner.service import LearnerService


def test_learning_event_types_enum():
    """Verify all required event types exist in the LearningEventType enum."""
    expected_types = [
        "course_started",
        "topic_started",
        "concept_learned",
        "question_presented",
        "question_answered",
        "answer_correct",
        "answer_incorrect",
        "hint_requested",
        "explanation_requested",
        "assessment_started",
        "assessment_completed",
    ]
    for event_name in expected_types:
        assert event_name in [e.value for e in LearningEventType]


@pytest.mark.asyncio
async def test_learning_event_repository(db_session: AsyncSession):
    """Test creating and querying learning events."""
    user_repo = UserRepository(db_session)
    event_repo = LearningEventRepository(db_session)

    user = await user_repo.create(User(username="event_user", display_name="Event User"))
    await db_session.commit()

    # Log 3 events
    await event_repo.record_event(
        user_id=user.id,
        event_type=LearningEventType.COURSE_STARTED.value,
        payload={"course_name": "Python"},
    )
    await event_repo.record_event(
        user_id=user.id,
        event_type=LearningEventType.CONCEPT_LEARNED.value,
        payload={"concept_name": "Variables"},
    )
    await event_repo.record_event(
        user_id=user.id,
        event_type=LearningEventType.QUESTION_ANSWERED.value,
        payload={"is_correct": True, "score": 1.0},
    )
    await db_session.commit()

    # Query events for user
    events = await event_repo.list_for_user(user.id)
    assert len(events) == 3
    event_types = [e.event_type for e in events]
    assert LearningEventType.QUESTION_ANSWERED.value in event_types
    assert LearningEventType.CONCEPT_LEARNED.value in event_types
    assert LearningEventType.COURSE_STARTED.value in event_types


@pytest.mark.asyncio
async def test_learner_service_log_event(db_session: AsyncSession):
    """Test logging and retrieving events via LearnerService."""
    service = LearnerService(db_session)
    user = await service.get_or_create_user("audit_user", "Audit User")

    logged = await service.log_event(
        user_id=user.id,
        event_type=LearningEventType.HINT_REQUESTED,
        payload={"hint_level": 1, "concept": "Loops"},
    )
    assert logged.id is not None
    assert logged.event_type == "hint_requested"

    user_events = await service.get_user_events(user.id)
    assert len(user_events) == 1
    assert user_events[0].payload["hint_level"] == 1
