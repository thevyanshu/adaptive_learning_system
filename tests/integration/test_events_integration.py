"""Integration tests verifying full event traceability from learner interactions to audit records."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.service import CurriculumService
from app.learner.events import LearningEventType
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_full_learning_event_audit_trail(db_session: AsyncSession):
    """Verify that user actions produce an immutable event timeline tracing all state changes."""
    curr_service = CurriculumService(db_session)
    learner_service = LearnerService(db_session)

    # 1. Ingest Course
    course_path = Path("data") / "courses" / "python.yaml"
    course = await curr_service.ingest_course_from_file(course_path)

    # 2. Create User
    user = await learner_service.get_or_create_user(
        username="audit_learner",
        display_name="Audit Learner",
    )

    # 3. Log course start
    await learner_service.log_event(
        user_id=user.id,
        event_type=LearningEventType.COURSE_STARTED,
        course_id=course.id,
        payload={"course_name": course.name},
    )

    variables_concept = next(c for c in course.topics[0].concepts if c.slug == "variables")

    # 4. View Lesson (should emit concept_learned)
    await learner_service.record_lesson_view(
        user_id=user.id,
        concept_id=variables_concept.id,
        course_id=course.id,
        topic_id=course.topics[0].id,
    )

    # 5. Answer Question Correctly (should emit question_answered and answer_correct)
    await learner_service.record_evidence(
        user_id=user.id,
        concept_id=variables_concept.id,
        is_correct=True,
        difficulty=0.3,
        course_id=course.id,
        topic_id=course.topics[0].id,
        question_id="q-var-1",
        response_time_ms=4500,
    )

    # 6. Answer Question Incorrectly (should emit question_answered and answer_incorrect)
    await learner_service.record_evidence(
        user_id=user.id,
        concept_id=variables_concept.id,
        is_correct=False,
        difficulty=0.7,
        course_id=course.id,
        topic_id=course.topics[0].id,
        question_id="q-var-2",
        response_time_ms=12000,
    )

    # 7. Query entire event log for user
    events = await learner_service.get_user_events(user.id, limit=50)

    assert len(events) == 6

    event_types = [e.event_type for e in events]
    assert event_types.count(LearningEventType.COURSE_STARTED.value) == 1
    assert event_types.count(LearningEventType.CONCEPT_LEARNED.value) == 1
    assert event_types.count(LearningEventType.QUESTION_ANSWERED.value) == 2
    assert event_types.count(LearningEventType.ANSWER_CORRECT.value) == 1
    assert event_types.count(LearningEventType.ANSWER_INCORRECT.value) == 1

    # Verify payload metadata contains audit metrics
    q2_events = [e for e in events if e.payload.get("question_id") == "q-var-2"]
    assert len(q2_events) == 1
    assert q2_events[0].payload["is_correct"] is False
    assert q2_events[0].payload["delta_mastery"] < 0
    assert q2_events[0].payload["response_time_ms"] == 12000

    q1_events = [e for e in events if e.payload.get("question_id") == "q-var-1"]
    assert len(q1_events) == 1
    assert q1_events[0].payload["is_correct"] is True
    assert q1_events[0].payload["delta_mastery"] > 0
