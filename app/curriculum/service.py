"""Curriculum service orchestrating course validation, DAG verification, and database ingestion."""

import logging
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.graph import validate_dag
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import (
    ConceptDependencyRepository,
    ConceptRepository,
    CourseRepository,
    TopicRepository,
)
from app.curriculum.schemas import ConceptDependencySchema, CourseIngestSchema

logger = logging.getLogger(__name__)


class CurriculumService:
    """Service handling curriculum business logic, graph validation, and course ingestion."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.course_repo = CourseRepository(session)
        self.topic_repo = TopicRepository(session)
        self.concept_repo = ConceptRepository(session)
        self.dependency_repo = ConceptDependencyRepository(session)

    async def ingest_course_from_yaml(self, yaml_content: str) -> Course:
        """Parse, validate, and ingest course content from a YAML string."""
        raw_data = yaml.safe_load(yaml_content)
        return await self.ingest_course_from_dict(raw_data)

    async def ingest_course_from_file(self, file_path: str | Path) -> Course:
        """Load YAML course file from filesystem and ingest into the database."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Course definition file not found: {path}")

        content = path.read_text(encoding="utf-8")
        return await self.ingest_course_from_yaml(content)

    async def ingest_course_from_dict(self, data: dict[str, Any]) -> Course:
        """Validate course schema and DAG structure, then transactionally persist the curriculum."""
        # 1. Validate schema with Pydantic
        course_schema = CourseIngestSchema.model_validate(data)

        # 2. Extract concepts and prerequisite pairs for DAG validation
        concept_slugs: set[str] = set()
        dependencies: list[tuple[str, str, str]] = []  # (concept_slug, prereq_slug, strength)

        for topic in course_schema.topics:
            for concept in topic.concepts:
                if concept.slug in concept_slugs:
                    raise ValueError(f"Duplicate concept slug '{concept.slug}' in course")
                concept_slugs.add(concept.slug)

                for prereq in concept.prerequisites:
                    if isinstance(prereq, str):
                        dependencies.append((concept.slug, prereq, "required"))
                    elif isinstance(prereq, ConceptDependencySchema):
                        dependencies.append(
                            (concept.slug, prereq.prerequisite_slug, prereq.strength)
                        )

        # 3. Validate DAG acyclicity
        dag_pairs = [(c, p) for c, p, _ in dependencies]
        topological_order = validate_dag(concept_slugs, dag_pairs)
        logger.info(
            f"Validated course '{course_schema.name}' with {len(concept_slugs)} concepts. "
            f"Topological order: {' -> '.join(topological_order)}"
        )

        # 4. Check for existing course with same slug and clean up if re-ingesting
        existing_course = await self.course_repo.get_by_slug(course_schema.slug)
        if existing_course:
            logger.info(f"Replacing existing course with slug '{course_schema.slug}'")
            await self.course_repo.delete(existing_course.id)
            await self.session.flush()

        # 5. Persist Course entity
        course = Course(
            name=course_schema.name,
            slug=course_schema.slug,
            description=course_schema.description,
            version=course_schema.version,
            is_active=True,
        )
        await self.course_repo.create(course)

        # 6. Persist Topics and Concepts
        slug_to_concept_id: dict[str, str] = {}

        for topic_schema in course_schema.topics:
            topic = Topic(
                course_id=course.id,
                name=topic_schema.name,
                slug=topic_schema.slug,
                description=topic_schema.description,
                order_index=topic_schema.order_index,
            )
            await self.topic_repo.create(topic)

            for concept_schema in topic_schema.concepts:
                concept = Concept(
                    topic_id=topic.id,
                    name=concept_schema.name,
                    slug=concept_schema.slug,
                    description=concept_schema.description,
                    difficulty_estimate=concept_schema.difficulty,
                    order_index=concept_schema.order_index,
                )
                await self.concept_repo.create(concept)
                slug_to_concept_id[concept.slug] = concept.id

        # 7. Persist Concept Dependencies
        for concept_slug, prereq_slug, strength in dependencies:
            concept_id = slug_to_concept_id[concept_slug]
            prereq_id = slug_to_concept_id[prereq_slug]
            await self.dependency_repo.add_dependency(
                concept_id=concept_id,
                prerequisite_id=prereq_id,
                strength=strength,
            )

        await self.session.commit()

        # Re-fetch course with full hierarchy populated
        hydrated_course = await self.course_repo.get_by_id(course.id)
        if not hydrated_course:
            raise RuntimeError("Failed to reload ingested course")

        return hydrated_course
