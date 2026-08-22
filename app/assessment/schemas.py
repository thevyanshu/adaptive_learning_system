"""Pydantic schemas and enums for questions, evaluation, generation, and assessment sessions."""

from datetime import datetime
from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


class QuestionType(StrEnum):
    """Supported question format types."""

    MCQ = "mcq"
    TRUE_FALSE = "true_false"
    SHORT_ANSWER = "short_answer"


class QuestionBaseSchema(BaseModel):
    """Base schema for question fields."""

    prompt: str = Field(min_length=5, description="Question text prompt")
    type: QuestionType = Field(description="Question format type (mcq, true_false, short_answer)")
    difficulty: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Difficulty score normalized between 0.0 (easiest) and 1.0 (hardest)",
    )
    answer: str = Field(min_length=1, description="Expected correct answer or answer key")
    options: list[str] = Field(
        default_factory=list,
        description="List of options for multiple choice or true/false questions",
    )
    explanation: str = Field(
        min_length=5,
        description="Detailed explanation/reasoning clarifying why the answer is correct",
    )


class QuestionCreateSchema(QuestionBaseSchema):
    """Schema for creating a new question with associated concept IDs."""

    concept_ids: list[str] = Field(
        min_length=1,
        description="IDs of concepts linked to this question (first is primary)",
    )

    @model_validator(mode="after")
    def validate_question_structure(self) -> "QuestionCreateSchema":
        """Validate question options and answer consistency."""
        clean_answer = self.answer.strip()
        if self.type == QuestionType.MCQ:
            if len(self.options) < 2:
                raise ValueError("Multiple choice questions must have at least 2 options")
            clean_options = [opt.strip() for opt in self.options]
            if clean_answer not in clean_options:
                raise ValueError(
                    f"Correct answer '{clean_answer}' must be present in options: {clean_options}"
                )
        elif self.type == QuestionType.TRUE_FALSE:
            clean_options = [opt.strip().lower() for opt in self.options]
            if not clean_options:
                self.options = ["True", "False"]
            clean_tf_options = [opt.strip().lower() for opt in self.options]
            if clean_answer.lower() not in clean_tf_options:
                raise ValueError(
                    f"True/False answer '{clean_answer}' must be in options: {self.options}"
                )
        elif self.type == QuestionType.SHORT_ANSWER:
            # Short answers do not require options
            if not self.options:
                self.options = []

        return self


class QuestionResponseSchema(BaseModel):
    """Schema for returning full question details."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    prompt: str
    type: str
    difficulty: float
    answer: str
    options: list[str]
    explanation: str
    is_active: bool
    created_at: datetime
    concept_ids: list[str] = Field(default_factory=list)


class GeneratedQuestionSchema(BaseModel):
    """Structured LLM output schema for a generated question."""

    prompt: str = Field(description="Clear and concise question prompt")
    type: QuestionType = Field(description="mcq, true_false, or short_answer")
    difficulty: float = Field(
        ge=0.0,
        le=1.0,
        description="Target difficulty level between 0.0 and 1.0",
    )
    answer: str = Field(
        description="The exact correct answer matching one of the options (for MCQ/TF)"
    )
    options: list[str] = Field(
        default_factory=list,
        description="List of 3-4 options for MCQ, or ['True', 'False'] for true_false",
    )
    explanation: str = Field(
        description="Step-by-step reasoning explaining why the answer is correct"
    )

    @field_validator("difficulty")
    @classmethod
    def round_difficulty(cls, val: float) -> float:
        return round(val, 2)


class GeneratedQuestionBatchSchema(BaseModel):
    """Batch container for multiple generated questions."""

    questions: list[GeneratedQuestionSchema] = Field(
        min_length=1,
        description="Collection of generated questions for the given concept",
    )


class QuestionFilterSchema(BaseModel):
    """Filters for querying question bank."""

    concept_id: str | None = None
    course_id: str | None = None
    question_type: QuestionType | None = None
    min_difficulty: float = Field(default=0.0, ge=0.0, le=1.0)
    max_difficulty: float = Field(default=1.0, ge=0.0, le=1.0)
    limit: int = Field(default=20, ge=1, le=100)


class EvaluationResult(BaseModel):
    """Unified result of an answer evaluation."""

    is_correct: bool
    score: float = Field(ge=0.0, le=1.0, description="Normalized score 0.0 to 1.0")
    feedback: str = Field(description="Educational feedback on the answer")
    eval_method: str = Field(description="'deterministic' or 'llm'")


class ShortAnswerEvaluationSchema(BaseModel):
    """Structured output schema for LLM semantic short-answer evaluation."""

    is_correct: bool = Field(description="Whether the user's answer is conceptually accurate")
    confidence: float = Field(
        ge=0.0,
        le=1.0,
        description="LLM evaluator confidence in this verdict",
    )
    explanation: str = Field(
        description="Concise educational feedback explaining why the answer is correct or incorrect",
    )


class AnswerSubmissionSchema(BaseModel):
    """Schema for submitting an answer to an assessment question."""

    question_id: str
    user_answer: str = Field(min_length=1, description="Learner's response")
    response_time_ms: float = Field(default=0.0, ge=0.0, description="Time taken in milliseconds")


class QuestionAttemptResponseSchema(BaseModel):
    """Schema for returning question attempt record."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    assessment_attempt_id: str
    question_id: str
    concept_id: str
    user_answer: str
    is_correct: bool
    score: float
    difficulty: float
    response_time_ms: float
    feedback: str
    eval_method: str
    created_at: datetime


class AssessmentAttemptResponseSchema(BaseModel):
    """Schema for returning assessment attempt state."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    course_id: str
    status: str
    score: float
    total_questions: int
    correct_questions: int
    started_at: datetime
    completed_at: datetime | None
    question_attempts: list[QuestionAttemptResponseSchema] = Field(default_factory=list)


class AssessmentSummarySchema(BaseModel):
    """Final assessment summary report."""

    attempt_id: str
    user_id: str
    course_id: str
    status: str
    total_questions: int
    correct_questions: int
    score_percentage: float
    duration_seconds: float
    attempts: list[QuestionAttemptResponseSchema]
