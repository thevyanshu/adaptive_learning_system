"""Pydantic schemas for User models, learner concept state, events, and mastery serialization."""

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class UserCreateSchema(BaseModel):
    """Schema for registering or creating a new user."""

    username: str = Field(min_length=2, max_length=100, description="Unique username")
    display_name: str = Field(min_length=1, max_length=255, description="Display name of learner")
    email: str | None = Field(default=None, max_length=255, description="Optional email address")


class UserResponseSchema(BaseModel):
    """Schema for returning user details."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    username: str
    display_name: str
    email: str | None
    is_active: bool
    created_at: datetime


class UserConceptStateResponseSchema(BaseModel):
    """Schema for returning a learner's knowledge state on a concept."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    concept_id: str
    concept_name: str | None = None
    concept_slug: str | None = None
    mastery: float
    recall_mastery: float = 0.0
    application_mastery: float = 0.0
    analysis_mastery: float = 0.0
    confidence: float = 0.5
    stability: float = 1.0
    misconception_count: int = 0
    attempt_count: int = 0
    correct_count: int = 0
    last_assessed_at: datetime | None = None
    last_learned_at: datetime | None = None
    status: str = "unlearned"


class LearnerCourseProgressSchema(BaseModel):
    """Summary of learner progress and overall mastery across a course."""

    user_id: str
    course_id: str
    course_name: str
    total_concepts: int
    mastered_concepts: int
    learning_concepts: int
    unlearned_concepts: int
    average_mastery: float
    concept_states: list[UserConceptStateResponseSchema]

    @property
    def overall_progress(self) -> float:
        """Percentage of course concepts mastered."""
        return self.mastered_concepts / self.total_concepts if self.total_concepts > 0 else 0.0


class LearningEventCreateSchema(BaseModel):
    """Schema for logging a learning event."""

    user_id: str
    event_type: str
    course_id: str | None = None
    topic_id: str | None = None
    concept_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)


class LearningEventResponseSchema(BaseModel):
    """Schema for querying logged learning events."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    event_type: str
    course_id: str | None = None
    topic_id: str | None = None
    concept_id: str | None = None
    payload: dict[str, Any] = Field(default_factory=dict)
    created_at: datetime
