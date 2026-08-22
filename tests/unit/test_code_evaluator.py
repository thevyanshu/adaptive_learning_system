"""Unit tests for isolated Python code evaluator (V3.4)."""

import pytest

from app.assessment.code_evaluator import CodeEvaluator


@pytest.mark.asyncio
async def test_code_evaluator_successful_submission():
    """Test evaluating valid Python code passing test assertions."""
    evaluator = CodeEvaluator()
    student_code = """
def double_val(x: int) -> int:
    return x * 2
"""
    test_assertions = """
assert double_val(2) == 4
assert double_val(0) == 0
assert double_val(-3) == -6
"""
    result = await evaluator.evaluate_submission(
        student_code=student_code,
        test_assertions=test_assertions,
        generate_pedagogical_hint=False,
    )

    assert result.is_passed is True
    assert result.failed_assertion is None
    assert result.execution_time_ms > 0


@pytest.mark.asyncio
async def test_code_evaluator_failed_assertion():
    """Test evaluating code that fails an assertion."""
    evaluator = CodeEvaluator()
    student_code = """
def double_val(x: int) -> int:
    return x + 1  # Buggy implementation
"""
    test_assertions = """
assert double_val(2) == 4
"""
    result = await evaluator.evaluate_submission(
        student_code=student_code,
        test_assertions=test_assertions,
        generate_pedagogical_hint=False,
    )

    assert result.is_passed is False
    assert result.failed_assertion is not None
    assert "AssertionError" in result.stderr


@pytest.mark.asyncio
async def test_code_evaluator_timeout_protection():
    """Test timeout protection on infinite loop code."""
    evaluator = CodeEvaluator()
    infinite_loop_code = """
while True:
    pass
"""
    result = await evaluator.evaluate_submission(
        student_code=infinite_loop_code,
        test_assertions="",
        timeout_seconds=0.5,
        generate_pedagogical_hint=False,
    )

    assert result.is_passed is False
    assert "ExecutionTimedOut" in result.stderr
