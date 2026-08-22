"""Evaluation tests running synthetic learner simulations against curriculum policies (V1.9)."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.service import CurriculumService
from app.evaluation.runner import OfflineEvaluationRunner
from app.evaluation.synthetic import FAST_LEARNER, STRUGGLING_LEARNER


@pytest.mark.asyncio
async def test_synthetic_evaluation_runner_zero_prerequisite_violations(
    db_session: AsyncSession,
):
    """Test that curriculum engine runs synthetic learner simulations with 0 prerequisite violations."""
    curr_service = CurriculumService(db_session)
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")

    runner = OfflineEvaluationRunner(db_session)

    # 1. Evaluate Fast Learner persona
    res_fast = await runner.run_simulation(persona=FAST_LEARNER, course_id=course.id, steps=6)
    assert res_fast.prerequisite_violations == 0
    assert res_fast.next_concept_accuracy == 1.0
    assert res_fast.concepts_practiced >= 2

    # 2. Evaluate Struggling Learner persona
    res_struggling = await runner.run_simulation(
        persona=STRUGGLING_LEARNER, course_id=course.id, steps=6
    )
    assert res_struggling.prerequisite_violations == 0
    assert res_struggling.next_concept_accuracy == 1.0
