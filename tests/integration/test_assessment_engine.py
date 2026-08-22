"""Integration tests for end-to-end Assessment Engine session lifecycle and mastery updates."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.service import AssessmentService, QuestionService
from app.curriculum.service import CurriculumService
from app.learner.events import LearningEventType
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_assessment_session_full_lifecycle(db_session: AsyncSession):
    """Test full assessment workflow: start session -> answer questions -> mastery update -> complete session."""
    curr_service = CurriculumService(db_session)
    q_service = QuestionService(db_session)
    assessment_service = AssessmentService(db_session)
    learner_service = LearnerService(db_session)

    # 1. Ingest Course & Questions
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")
    await q_service.ingest_questions_from_file(Path("data") / "questions" / "python_questions.yaml")

    # 2. Register learner
    user = await learner_service.get_or_create_user(
        username="learner_charlie",
        display_name="Charlie Learner",
    )

    # 3. Start Assessment Session for course (4 questions)
    attempt, questions = await assessment_service.start_assessment_session(
        user_id=user.id,
        course_id=course.id,
        question_count=4,
    )

    assert attempt.id is not None
    assert attempt.status == "in_progress"
    assert len(questions) == 4

    # 4. Answer Question 1 correctly
    q1 = questions[0]
    qa1, eval1, mastery1 = await assessment_service.submit_question_answer(
        assessment_attempt_id=attempt.id,
        question_id=q1.id,
        user_answer=q1.answer,  # Correct answer
        response_time_ms=3500,
    )
    assert eval1.is_correct is True
    assert eval1.score == 1.0
    assert mastery1.new_mastery > 0.0
    assert qa1.is_correct is True

    # 5. Answer Question 2 incorrectly
    q2 = questions[1]
    qa2, eval2, mastery2 = await assessment_service.submit_question_answer(
        assessment_attempt_id=attempt.id,
        question_id=q2.id,
        user_answer="completely_wrong_answer_xyz",  # Incorrect answer
        response_time_ms=8000,
    )
    assert eval2.is_correct is False
    assert eval2.score == 0.0
    assert qa2.is_correct is False

    # 6. Answer Question 3 & 4 correctly
    q3 = questions[2]
    await assessment_service.submit_question_answer(
        assessment_attempt_id=attempt.id,
        question_id=q3.id,
        user_answer=q3.answer,
        response_time_ms=2000,
    )

    q4 = questions[3]
    await assessment_service.submit_question_answer(
        assessment_attempt_id=attempt.id,
        question_id=q4.id,
        user_answer=q4.answer,
        response_time_ms=4000,
    )

    # 7. Complete the assessment session
    summary = await assessment_service.complete_assessment_session(attempt.id)
    assert summary.status == "completed"
    assert summary.total_questions == 4
    assert summary.correct_questions == 3
    assert summary.score_percentage == 75.0
    assert len(summary.attempts) == 4

    # 8. Verify learning events include assessment_started and assessment_completed
    events = await learner_service.get_user_events(user.id, limit=50)
    event_types = [e.event_type for e in events]
    assert LearningEventType.ASSESSMENT_STARTED.value in event_types
    assert LearningEventType.ASSESSMENT_COMPLETED.value in event_types
    assert LearningEventType.QUESTION_ANSWERED.value in event_types
