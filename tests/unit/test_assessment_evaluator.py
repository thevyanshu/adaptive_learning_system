"""Unit tests for AssessmentEvaluator deterministic and LLM grading."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.assessment.evaluator import AssessmentEvaluator
from app.assessment.models import Question
from app.assessment.schemas import ShortAnswerEvaluationSchema
from app.llm.client import GroqLLMClient


@pytest.mark.asyncio
async def test_evaluate_mcq_deterministic():
    """Test deterministic MCQ evaluation by text and letter/number index."""
    evaluator = AssessmentEvaluator()
    q = Question(
        prompt="What is 2+2?",
        type="mcq",
        difficulty=0.1,
        answer="4",
        options=["3", "4", "5"],
        explanation="2+2=4",
    )

    # Exact match
    res1 = await evaluator.evaluate_answer(q, "4")
    assert res1.is_correct is True
    assert res1.eval_method == "deterministic"

    # Letter choice 'B' (index 1 -> '4')
    res2 = await evaluator.evaluate_answer(q, "B")
    assert res2.is_correct is True

    # Numeric choice '2' (1-based index 2 -> '4')
    res3 = await evaluator.evaluate_answer(q, "2")
    assert res3.is_correct is True

    # Wrong answer
    res4 = await evaluator.evaluate_answer(q, "3")
    assert res4.is_correct is False
    assert "Incorrect" in res4.feedback


@pytest.mark.asyncio
async def test_evaluate_true_false_deterministic():
    """Test True/False boolean normalization and evaluation."""
    evaluator = AssessmentEvaluator()
    q = Question(
        prompt="Python is dynamically typed.",
        type="true_false",
        difficulty=0.2,
        answer="True",
        options=["True", "False"],
        explanation="Python is dynamic",
    )

    assert (await evaluator.evaluate_answer(q, "True")).is_correct is True
    assert (await evaluator.evaluate_answer(q, "t")).is_correct is True
    assert (await evaluator.evaluate_answer(q, "1")).is_correct is True
    assert (await evaluator.evaluate_answer(q, "False")).is_correct is False
    assert (await evaluator.evaluate_answer(q, "0")).is_correct is False


@pytest.mark.asyncio
async def test_evaluate_short_answer_exact_match():
    """Test short answer exact match bypasses LLM."""
    evaluator = AssessmentEvaluator()
    q = Question(
        prompt="What keyword defines a function?",
        type="short_answer",
        difficulty=0.2,
        answer="def",
        options=[],
        explanation="def defines functions",
    )

    res = await evaluator.evaluate_answer(q, "def")
    assert res.is_correct is True
    assert res.eval_method == "deterministic"


@pytest.mark.asyncio
async def test_evaluate_short_answer_llm_semantic():
    """Test short answer semantic grading via LLM when string differs."""
    mock_client = MagicMock(spec=GroqLLMClient)
    mock_client.generate_structured = AsyncMock(
        return_value=ShortAnswerEvaluationSchema(
            is_correct=True,
            confidence=0.95,
            explanation="The answer correctly identifies the dunder init initializer.",
        )
    )

    evaluator = AssessmentEvaluator(llm_client=mock_client)
    q = Question(
        prompt="What is the Python constructor method?",
        type="short_answer",
        difficulty=0.4,
        answer="__init__",
        options=[],
        explanation="__init__ initializes objects",
    )

    res = await evaluator.evaluate_answer(q, "the dunder init method")
    assert res.is_correct is True
    assert res.eval_method == "llm"
    assert "init" in res.feedback
