"""Unit tests for personalized teaching context and lesson generation (V2.3)."""

from unittest.mock import AsyncMock

import pytest

from app.content.service import (
    ContentService,
    LearnerTeachingContext,
    StructuredLessonSchema,
    TeachingStrategy,
)
from app.llm.client import GroqLLMClient


@pytest.mark.asyncio
async def test_personalized_teaching_context_incorporates_misconceptions():
    """Test that personalized teaching context includes diagnosed misconceptions in prompt."""
    mock_llm = AsyncMock(spec=GroqLLMClient)
    mock_llm.generate_structured.return_value = StructuredLessonSchema(
        title="Pointers in Python",
        overview="Python variables are pointers referencing memory objects.",
        code_example="x = [1, 2]\ny = x\ny.append(3)",
        analogy="Think of a name tag attached to a physical item.",
        common_misconceptions="Variables do not hold values directly.",
        key_takeaway="Assignment creates aliases to the same object.",
        strategy_used=TeachingStrategy.WORKED_EXAMPLE,
    )

    content_service = ContentService(llm_client=mock_llm)

    context = LearnerTeachingContext(
        concept_name="Variables",
        concept_description="Variables as memory pointers",
        overall_mastery=0.35,
        recall_mastery=0.60,
        application_mastery=0.20,
        confidence=0.45,
        active_misconceptions=["mental_model_error (variables as boxes)"],
    )

    lesson = await content_service.generate_personalized_lesson(context)
    assert lesson is not None
    assert lesson.strategy_used == TeachingStrategy.WORKED_EXAMPLE

    # Verify LLM was called with the misconception context
    call_args = mock_llm.generate_structured.call_args
    assert "Known Active Misconceptions" in call_args.kwargs["prompt"]
    assert "mental_model_error" in call_args.kwargs["prompt"]
