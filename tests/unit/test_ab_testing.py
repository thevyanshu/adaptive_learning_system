"""Unit tests for A/B curriculum strategy benchmark (V3.5 — V3.7)."""

from pathlib import Path

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.service import CurriculumService
from app.evaluation.ab_testing import ABExperimentRunner, CurriculumStrategy
from app.evaluation.synthetic import FAST_LEARNER


@pytest.mark.asyncio
async def test_ab_strategy_benchmark_runner(db_session: AsyncSession):
    """Test running comparative A/B curriculum benchmarks."""
    curr_service = CurriculumService(db_session)
    course = await curr_service.ingest_course_from_file(Path("data") / "courses" / "python.yaml")

    runner = ABExperimentRunner(db_session)

    # Run Benchmark on Adaptive strategy
    result_adaptive = await runner.run_strategy_benchmark(
        strategy=CurriculumStrategy.D_FULL_ADAPTIVE,
        persona=FAST_LEARNER,
        course_id=course.id,
        steps=5,
    )

    assert result_adaptive is not None
    assert result_adaptive.strategy == CurriculumStrategy.D_FULL_ADAPTIVE
    assert result_adaptive.persona_name == FAST_LEARNER.name
    assert result_adaptive.steps_simulated == 5
    assert result_adaptive.prerequisite_violations == 0
