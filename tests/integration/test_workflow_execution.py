"""Integration tests for end-to-end LangGraph LearningWorkflowRunner execution."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.workflow import LearningWorkflowRunner
from app.assessment.service import QuestionService
from app.curriculum.service import CurriculumService
from app.learner.service import LearnerService


@pytest.mark.asyncio
async def test_full_workflow_runner_lifecycle(db_session: AsyncSession):
    """Test full interactive workflow lifecycle across two consecutive learning steps."""
    curr_service = CurriculumService(db_session)
    q_service = QuestionService(db_session)
    learner_service = LearnerService(db_session)

    # 1. Ingest Course and Seed Questions
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")
    await q_service.ingest_questions_from_file(Path("data") / "questions" / "python_questions.yaml")

    # 2. Register Learner
    user = await learner_service.get_or_create_user(
        username="learner_dan",
        display_name="Dan Learner",
    )

    # 3. Create Session Factory wrapper bound to the test session
    class TestSessionFactory:
        def __call__(self):
            return self

        async def __aenter__(self):
            return db_session

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass

    runner = LearningWorkflowRunner(session_factory=TestSessionFactory())

    # 4. Step 1: Prepare lesson & question
    state1 = await runner.prepare_lesson_and_question(
        user_id=user.id,
        course_id=course.id,
        max_steps=5,
    )

    assert state1["current_concept_slug"] == "variables"
    assert state1["lesson_title"] is not None
    assert len(state1["lesson_full_markdown"]) > 50
    assert state1["question_id"] is not None
    assert state1["question_prompt"] is not None

    # 5. Step 1: Submit Answer
    # Find the actual question to submit the right answer
    q1 = await q_service.get_question_by_id(state1["question_id"])
    state1_updated = await runner.submit_answer_and_update(
        state=state1,
        learner_answer=q1.answer,
        response_time_ms=3000,
    )

    assert state1_updated["is_correct"] is True
    assert state1_updated["new_mastery"] > 0.0
    assert state1_updated["step_count"] == 1

    # 6. Verify concept mastery was updated in database
    db_state = await learner_service.get_concept_state(user.id, state1["current_concept_id"])
    assert db_state.mastery == state1_updated["new_mastery"]

    # 7. Step 2: Prepare next lesson
    state2 = await runner.prepare_lesson_and_question(
        user_id=user.id,
        course_id=course.id,
        max_steps=5,
    )

    assert state2["step_count"] == 0 or state2["current_concept_id"] is not None
    assert state2["lesson_title"] is not None
