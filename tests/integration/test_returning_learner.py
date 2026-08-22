"""Integration tests for Returning Learner Diagnostic flow and knowledge calibration."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.service import AssessmentService, QuestionService
from app.curriculum.service import CurriculumService
from app.learner.diagnostic import DiagnosticService
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_returning_learner_diagnostic_lifecycle(db_session: AsyncSession):
    """Test full returning learner diagnostic lifecycle:
    1. Study initial concept
    2. Experience a failure on concept 2 (marking it weak)
    3. Return in new session -> detect returning learner & recommend diagnostic
    4. Run 2-question diagnostic
    5. Calibrate knowledge state
    6. Verify updated mastery in database
    """
    curr_service = CurriculumService(db_session)
    q_service = QuestionService(db_session)
    learner_service = LearnerService(db_session)
    diag_service = DiagnosticService(db_session)
    assess_service = AssessmentService(db_session)

    # 1. Ingest Course & Question Bank
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")
    await q_service.ingest_questions_from_file(Path("data") / "questions" / "python_questions.yaml")

    # 2. Register Learner
    user = await learner_service.get_or_create_user(
        username="learner_emma",
        display_name="Emma Learner",
    )

    # 3. Simulate first session: Answer 1 question correctly for variables, 1 incorrectly for data-types
    var_concept = await curr_service.concept_repo.get_by_slug("variables")
    dt_concept = await curr_service.concept_repo.get_by_slug("data-types")

    await learner_service.record_evidence(
        user_id=user.id,
        concept_id=var_concept.id,
        is_correct=True,
        difficulty=0.3,
        course_id=course.id,
    )
    await learner_service.record_evidence(
        user_id=user.id,
        concept_id=dt_concept.id,
        is_correct=False,
        difficulty=0.5,
        course_id=course.id,
    )
    await db_session.commit()

    # 4. User returns in a new session
    profile = await diag_service.detect_returning_learner(user.id, course.id)
    assert profile.is_returning is True
    assert profile.is_diagnostic_recommended is True
    assert dt_concept.id in profile.weak_concept_ids

    # 5. Build Diagnostic Assessment
    attempt, questions = await diag_service.build_diagnostic_assessment(
        user_id=user.id,
        course_id=course.id,
        question_count=2,
    )
    assert len(questions) == 2

    # 6. Answer diagnostic questions
    for q in questions:
        await assess_service.submit_question_answer(
            assessment_attempt_id=attempt.id,
            question_id=q.id,
            user_answer=q.answer,  # Answer correctly in diagnostic to recover
            response_time_ms=2500,
        )

    # 7. Calibrate knowledge state
    cal_summary = await diag_service.calibrate_knowledge_state(attempt.id)
    assert cal_summary.score_percentage == 100.0
    assert len(cal_summary.calibrated_concept_ids) > 0

    # 8. Verify data-types mastery improved after calibration
    dt_state = await learner_service.get_concept_state(user.id, dt_concept.id)
    assert dt_state.mastery > 0.15
    assert dt_state.attempt_count == 2
