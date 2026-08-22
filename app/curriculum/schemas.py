"""Pydantic schemas for curriculum validation, course ingestion, and API responses."""

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ConceptDependencySchema(BaseModel):
    """Schema for a single prerequisite relationship in course definition."""

    prerequisite_slug: str = Field(description="Slug of the required prerequisite concept")
    strength: str = Field(
        default="required",
        description="Dependency strength: 'required' or 'recommended'",
    )


class ConceptIngestSchema(BaseModel):
    """Schema for defining a concept during course ingestion."""

    name: str = Field(min_length=1, max_length=255, description="Human-readable concept name")
    slug: str = Field(min_length=1, max_length=255, description="Unique slug for concept")
    description: str = Field(default="", description="Pedagogical description of concept")
    difficulty: float = Field(
        default=0.3,
        description="Difficulty estimate: 0.0-1.0 normalized or 1-5 integer",
    )
    order_index: int = Field(default=0, description="Display order within topic")
    prerequisites: list[str | ConceptDependencySchema] = Field(
        default_factory=list,
        description="List of prerequisite concept slugs or dependency objects",
    )

    @field_validator("difficulty", mode="before")
    @classmethod
    def normalize_difficulty(cls, val: float | int) -> float:
        """Normalize difficulty from 1-5 scale or 0.0-1.0 scale."""
        if isinstance(val, int) and not isinstance(val, bool) and 1 <= val <= 5:
            return round((float(val) - 1.0) / 4.0, 2)
        val_float = float(val)
        if 1.0 < val_float <= 5.0:
            return round((val_float - 1.0) / 4.0, 2)
        if 0.0 <= val_float <= 1.0:
            return round(val_float, 2)
        raise ValueError(f"Difficulty must be between 0.0 and 1.0 (or 1 and 5), got {val}")


class TopicIngestSchema(BaseModel):
    """Schema for defining a topic during course ingestion."""

    name: str = Field(min_length=1, max_length=255, description="Topic name")
    slug: str = Field(min_length=1, max_length=255, description="Topic slug")
    description: str = Field(default="", description="Topic overview")
    order_index: int = Field(default=0, description="Display order within course")
    concepts: list[ConceptIngestSchema] = Field(
        min_length=1,
        description="List of concepts under this topic",
    )


class CourseIngestSchema(BaseModel):
    """Root schema for defining an entire course in YAML or JSON."""

    name: str = Field(min_length=1, max_length=255, description="Course title")
    slug: str = Field(min_length=1, max_length=255, description="Course unique slug")
    description: str = Field(default="", description="Detailed course description")
    version: str = Field(default="1.0.0", description="Semantic version string")
    topics: list[TopicIngestSchema] = Field(
        min_length=1,
        description="Ordered list of topics in course",
    )


# API Response Schemas
class ConceptResponse(BaseModel):
    """API response model for a concept."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    topic_id: str
    name: str
    slug: str
    description: str
    difficulty_estimate: float
    order_index: int
    prerequisites: list[str] = Field(default_factory=list)


class TopicResponse(BaseModel):
    """API response model for a topic."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    course_id: str
    name: str
    slug: str
    description: str
    order_index: int
    concepts: list[ConceptResponse] = Field(default_factory=list)


class CourseResponse(BaseModel):
    """API response model for course summary."""

    model_config = ConfigDict(from_attributes=True)

    id: str
    name: str
    slug: str
    description: str
    version: str
    is_active: bool


class CourseDetailResponse(CourseResponse):
    """API response model for full course details including topics and concepts."""

    topics: list[TopicResponse] = Field(default_factory=list)


CourseResponseSchema = CourseResponse
CourseDetailResponseSchema = CourseDetailResponse
ConceptResponseSchema = ConceptResponse
TopicResponseSchema = TopicResponse
