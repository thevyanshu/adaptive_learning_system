"""Curriculum module package."""

from app.curriculum.graph import (
    DependencyCycleError,
    MissingConceptError,
    get_transitive_dependents,
    get_transitive_prerequisites,
    validate_dag,
)
from app.curriculum.models import Concept, ConceptDependency, Course, Topic
from app.curriculum.repository import (
    ConceptDependencyRepository,
    ConceptRepository,
    CourseRepository,
    TopicRepository,
)
from app.curriculum.schemas import (
    ConceptDependencySchema,
    ConceptIngestSchema,
    ConceptResponse,
    CourseDetailResponse,
    CourseIngestSchema,
    CourseResponse,
    TopicIngestSchema,
    TopicResponse,
)
from app.curriculum.service import CurriculumService

__all__ = [
    "Course",
    "Topic",
    "Concept",
    "ConceptDependency",
    "CourseRepository",
    "TopicRepository",
    "ConceptRepository",
    "ConceptDependencyRepository",
    "CurriculumService",
    "CourseIngestSchema",
    "TopicIngestSchema",
    "ConceptIngestSchema",
    "ConceptDependencySchema",
    "CourseResponse",
    "CourseDetailResponse",
    "TopicResponse",
    "ConceptResponse",
    "validate_dag",
    "DependencyCycleError",
    "MissingConceptError",
    "get_transitive_prerequisites",
    "get_transitive_dependents",
]
