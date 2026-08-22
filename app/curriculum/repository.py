"""Repository layer for async database operations on curriculum models."""

from collections.abc import Sequence

from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.curriculum.models import Concept, ConceptDependency, Course, Topic


class CourseRepository:
    """Repository managing Course entity persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, course: Course) -> Course:
        """Persist a new course."""
        self.session.add(course)
        await self.session.flush()
        return course

    async def get_by_id(self, course_id: str) -> Course | None:
        """Retrieve course by ID including its topics and concepts."""
        stmt = (
            select(Course)
            .where(Course.id == course_id)
            .options(
                selectinload(Course.topics).selectinload(Topic.concepts),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, slug: str) -> Course | None:
        """Retrieve course by slug including its topics and concepts."""
        stmt = (
            select(Course)
            .where(Course.slug == slug)
            .options(
                selectinload(Course.topics).selectinload(Topic.concepts),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self, active_only: bool = True, limit: int | None = None) -> Sequence[Course]:
        """List all courses."""
        stmt = select(Course).order_by(Course.name)
        if active_only:
            stmt = stmt.where(Course.is_active.is_(True))
        if limit is not None:
            stmt = stmt.limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def delete(self, course_id: str) -> bool:
        """Delete a course by ID (cascades to topics and concepts)."""
        stmt = delete(Course).where(Course.id == course_id)
        result = await self.session.execute(stmt)
        return result.rowcount > 0


class TopicRepository:
    """Repository managing Topic entity persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, topic: Topic) -> Topic:
        """Persist a new topic."""
        self.session.add(topic)
        await self.session.flush()
        return topic

    async def get_by_id(self, topic_id: str) -> Topic | None:
        """Retrieve topic by ID."""
        stmt = select(Topic).where(Topic.id == topic_id).options(selectinload(Topic.concepts))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, course_id: str, slug: str) -> Topic | None:
        """Retrieve topic by course_id and topic slug."""
        stmt = (
            select(Topic)
            .where(Topic.course_id == course_id, Topic.slug == slug)
            .options(selectinload(Topic.concepts))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_course(self, course_id: str) -> Sequence[Topic]:
        """List topics for a given course ordered by order_index."""
        stmt = (
            select(Topic)
            .where(Topic.course_id == course_id)
            .order_by(Topic.order_index)
            .options(selectinload(Topic.concepts))
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class ConceptRepository:
    """Repository managing Concept entity persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, concept: Concept) -> Concept:
        """Persist a new concept."""
        self.session.add(concept)
        await self.session.flush()
        return concept

    async def get_by_id(self, concept_id: str) -> Concept | None:
        """Retrieve concept by ID with its prerequisite and dependent associations."""
        stmt = (
            select(Concept)
            .where(Concept.id == concept_id)
            .options(
                selectinload(Concept.topic),
                selectinload(Concept.prerequisite_associations).selectinload(
                    ConceptDependency.prerequisite
                ),
                selectinload(Concept.dependent_associations).selectinload(
                    ConceptDependency.concept
                ),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_slug(self, concept_slug: str) -> Concept | None:
        """Retrieve concept by unique slug."""
        stmt = (
            select(Concept)
            .where(Concept.slug == concept_slug)
            .options(
                selectinload(Concept.topic),
                selectinload(Concept.prerequisite_associations).selectinload(
                    ConceptDependency.prerequisite
                ),
                selectinload(Concept.dependent_associations).selectinload(
                    ConceptDependency.concept
                ),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().first()

    async def get_by_slug_in_course(self, course_id: str, concept_slug: str) -> Concept | None:
        """Retrieve concept by slug within a specific course."""
        stmt = (
            select(Concept)
            .join(Topic, Concept.topic_id == Topic.id)
            .where(Topic.course_id == course_id, Concept.slug == concept_slug)
            .options(
                selectinload(Concept.topic),
                selectinload(Concept.prerequisite_associations).selectinload(
                    ConceptDependency.prerequisite
                ),
                selectinload(Concept.dependent_associations).selectinload(
                    ConceptDependency.concept
                ),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_course(self, course_id: str) -> Sequence[Concept]:
        """List all concepts for a given course ordered by topic and concept order_index."""
        stmt = (
            select(Concept)
            .join(Topic, Concept.topic_id == Topic.id)
            .where(Topic.course_id == course_id)
            .order_by(Topic.order_index, Concept.order_index)
            .options(
                selectinload(Concept.topic),
                selectinload(Concept.prerequisite_associations).selectinload(
                    ConceptDependency.prerequisite
                ),
                selectinload(Concept.dependent_associations).selectinload(
                    ConceptDependency.concept
                ),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()


class ConceptDependencyRepository:
    """Repository managing ConceptDependency persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, dependency: ConceptDependency) -> ConceptDependency:
        """Persist a new concept dependency."""
        self.session.add(dependency)
        await self.session.flush()
        return dependency

    async def add_dependency(
        self,
        concept_id: str,
        prerequisite_id: str,
        strength: str = "required",
    ) -> ConceptDependency:
        """Create a prerequisite dependency relationship."""
        dependency = ConceptDependency(
            concept_id=concept_id,
            prerequisite_id=prerequisite_id,
            strength=strength,
        )
        self.session.add(dependency)
        await self.session.flush()
        return dependency

    async def list_for_course(self, course_id: str) -> Sequence[ConceptDependency]:
        """List all dependency records belonging to a course."""
        stmt = (
            select(ConceptDependency)
            .join(Concept, ConceptDependency.concept_id == Concept.id)
            .join(Topic, Concept.topic_id == Topic.id)
            .where(Topic.course_id == course_id)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
