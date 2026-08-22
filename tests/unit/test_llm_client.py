"""Unit tests for Groq LLM client wrapper, retries, and structured output parsing."""

from unittest.mock import AsyncMock, MagicMock

import pytest
from langchain_core.messages import AIMessage
from pydantic import BaseModel, Field

from app.llm.client import (
    GroqLLMService,
    LLMClientError,
    LLMStructuredOutputError,
)
from app.llm.schemas import StructuredExplanation


class SampleConceptOutput(BaseModel):
    """Test schema for structured LLM output."""

    concept_name: str = Field(description="Name of the concept")
    difficulty: int = Field(description="Difficulty level 1-5")
    prerequisites: list[str] = Field(default_factory=list)


@pytest.mark.asyncio
async def test_llm_generate_text(mock_llm_service: GroqLLMService, mock_chat_groq: MagicMock):
    """Test standard text generation through the LLM service."""
    mock_chat_groq.ainvoke = AsyncMock(
        return_value=AIMessage(content="Inheritance is an OOP mechanism.")
    )

    response = await mock_llm_service.generate_text(
        prompt="Explain inheritance in Python",
        system_prompt="You are an expert Python tutor.",
    )

    assert response == "Inheritance is an OOP mechanism."
    mock_chat_groq.ainvoke.assert_called_once()


@pytest.mark.asyncio
async def test_llm_generate_structured_success():
    """Test successful structured output generation with Pydantic validation."""
    service = GroqLLMService(api_key="mock_key", model_name="openai/gpt-oss-120b", max_retries=1)

    expected_data = SampleConceptOutput(
        concept_name="Variables",
        difficulty=1,
        prerequisites=[],
    )

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=expected_data)

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    service._llm = mock_llm

    result = await service.generate_structured(
        prompt="Define Variables concept",
        schema=SampleConceptOutput,
    )

    assert isinstance(result, SampleConceptOutput)
    assert result.concept_name == "Variables"
    assert result.difficulty == 1


@pytest.mark.asyncio
async def test_llm_structured_explanation():
    """Test structured explanation parsing using built-in schema."""
    service = GroqLLMService(api_key="mock_key", model_name="openai/gpt-oss-120b", max_retries=1)

    expected_explanation = StructuredExplanation(
        summary="Recursion is a function calling itself.",
        key_points=["Base case is required", "Recursive step approaches base case"],
        code_example="def fact(n): return 1 if n <= 1 else n * fact(n-1)",
    )

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(return_value=expected_explanation)

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    service._llm = mock_llm

    result = await service.generate_structured(
        prompt="Explain recursion",
        schema=StructuredExplanation,
    )

    assert result.summary == "Recursion is a function calling itself."
    assert len(result.key_points) == 2
    assert result.code_example is not None


@pytest.mark.asyncio
async def test_llm_retry_and_eventual_failure():
    """Test that transient errors are retried according to max_retries."""
    service = GroqLLMService(api_key="mock_key", model_name="openai/gpt-oss-120b", max_retries=2)

    mock_llm = MagicMock()
    mock_llm.ainvoke = AsyncMock(side_effect=RuntimeError("Groq 429 Rate Limit Exceeded"))
    service._llm = mock_llm

    with pytest.raises(LLMClientError, match="LLM generation failed"):
        await service.generate_text("Hello")

    assert mock_llm.ainvoke.call_count == 2


@pytest.mark.asyncio
async def test_llm_structured_output_failure():
    """Test structured output failure when validation fails."""
    service = GroqLLMService(api_key="mock_key", model_name="openai/gpt-oss-120b", max_retries=1)

    mock_structured_llm = MagicMock()
    mock_structured_llm.ainvoke = AsyncMock(side_effect=ValueError("Invalid JSON schema output"))

    mock_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    service._llm = mock_llm

    with pytest.raises(LLMStructuredOutputError, match="Failed to generate structured output"):
        await service.generate_structured(
            prompt="Define Variables",
            schema=SampleConceptOutput,
        )
