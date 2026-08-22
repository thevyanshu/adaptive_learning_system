"""Unit tests for QuestionGenerator with mocked LLM responses."""

from unittest.mock import AsyncMock, MagicMock

import pytest

from app.assessment.generator import QuestionGenerator
from app.assessment.schemas import (
    GeneratedQuestionBatchSchema,
    GeneratedQuestionSchema,
    QuestionType,
)
from app.llm.client import GroqLLMClient


@pytest.mark.asyncio
async def test_question_generator_success():
    """Test generating valid questions via LLM generator."""
    mock_client = MagicMock(spec=GroqLLMClient)
    mock_client.generate_structured = AsyncMock(
        return_value=GeneratedQuestionBatchSchema(
            questions=[
                GeneratedQuestionSchema(
                    prompt="What is a Python function?",
                    type=QuestionType.MCQ,
                    difficulty=0.3,
                    answer="A reusable block of code",
                    options=["A variable", "A reusable block of code", "A loop"],
                    explanation="Functions provide code modularity and reuse.",
                ),
                GeneratedQuestionSchema(
                    prompt="Functions cannot return values.",
                    type=QuestionType.TRUE_FALSE,
                    difficulty=0.2,
                    answer="False",
                    options=["True", "False"],
                    explanation="Functions can return objects using the return keyword.",
                ),
            ]
        )
    )

    generator = QuestionGenerator(llm_client=mock_client)
    questions = await generator.generate_questions_for_concept(
        concept_name="Functions",
        concept_description="Reusable blocks of code",
        count=2,
    )

    assert len(questions) == 2
    assert questions[0].type == QuestionType.MCQ
    assert questions[0].answer in questions[0].options
    assert questions[1].type == QuestionType.TRUE_FALSE


@pytest.mark.asyncio
async def test_question_generator_rejects_malformed_questions():
    """Test that the generator rejects MCQs whose answer is not present in options."""
    mock_client = MagicMock(spec=GroqLLMClient)
    mock_client.generate_structured = AsyncMock(
        return_value=GeneratedQuestionBatchSchema(
            questions=[
                # Malformed MCQ: answer 'X' not in options ['A', 'B']
                GeneratedQuestionSchema(
                    prompt="Malformed MCQ",
                    type=QuestionType.MCQ,
                    difficulty=0.5,
                    answer="X",
                    options=["A", "B"],
                    explanation="Should be rejected",
                ),
                # Valid MCQ
                GeneratedQuestionSchema(
                    prompt="Valid MCQ",
                    type=QuestionType.MCQ,
                    difficulty=0.5,
                    answer="A",
                    options=["A", "B"],
                    explanation="Valid question",
                ),
            ]
        )
    )

    generator = QuestionGenerator(llm_client=mock_client)
    questions = await generator.generate_questions_for_concept(
        concept_name="Test",
        concept_description="Test concept",
        count=2,
    )

    assert len(questions) == 1
    assert questions[0].prompt == "Valid MCQ"
