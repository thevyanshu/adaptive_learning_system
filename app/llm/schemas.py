"""Base Pydantic schemas for LLM structured output and generation requests."""

from pydantic import BaseModel, Field


class LLMResponseWrapper[T](BaseModel):
    """Standard wrapper for structured LLM outputs with execution metadata."""

    data: T
    raw_response: str | None = None
    model_used: str = ""
    prompt_tokens: int | None = None
    completion_tokens: int | None = None


class StructuredExplanation(BaseModel):
    """Schema for teaching content or diagnostic reasoning explanation."""

    summary: str = Field(description="High-level summary or headline")
    key_points: list[str] = Field(description="List of key points or explanations")
    code_example: str | None = Field(default=None, description="Optional illustrative code snippet")


class HealthCheckResponse(BaseModel):
    """API health status schema."""

    status: str
    environment: str
    database: dict[str, str | float | bool]
    version: str
