"""Repository layer for Question and QuestionConcept persistence."""

from collections.abc import Sequence

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.assessment.models import Question, QuestionConcept
from app.curriculum.models import Concept, Topic


class QuestionRepository:
    """Repository managing Question entity querying and persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(
        self,
        question: Question,
        concept_ids: list[str],
    ) -> Question:
        """Persist a new question and establish links to concepts."""
        self.session.add(question)
        await self.session.flush()

        for idx, concept_id in enumerate(concept_ids):
            link = QuestionConcept(
                question_id=question.id,
                concept_id=concept_id,
                is_primary=(idx == 0),
            )
            self.session.add(link)

        await self.session.flush()
        return question

    async def get_by_id(self, question_id: str) -> Question | None:
        """Retrieve question by ID with hydrated concept links."""
        stmt = (
            select(Question)
            .where(Question.id == question_id)
            .options(selectinload(Question.concept_links).selectinload(QuestionConcept.concept))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_by_concept(
        self,
        concept_id: str,
        question_type: str | None = None,
        min_difficulty: float = 0.0,
        max_difficulty: float = 1.0,
        limit: int = 20,
    ) -> Sequence[Question]:
        """Query questions testing a specific concept matching difficulty and type filters."""
        stmt = (
            select(Question)
            .join(QuestionConcept, Question.id == QuestionConcept.question_id)
            .where(
                QuestionConcept.concept_id == concept_id,
                Question.difficulty >= min_difficulty,
                Question.difficulty <= max_difficulty,
                Question.is_active.is_(True),
            )
            .options(selectinload(Question.concept_links).selectinload(QuestionConcept.concept))
        )

        if question_type:
            stmt = stmt.where(Question.type == question_type)

        stmt = stmt.order_by(Question.difficulty.asc()).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_by_course(
        self,
        course_id: str,
        limit: int = 100,
    ) -> Sequence[Question]:
        """Query all questions associated with concepts in a course."""
        stmt = (
            select(Question)
            .join(QuestionConcept, Question.id == QuestionConcept.question_id)
            .join(Concept, QuestionConcept.concept_id == Concept.id)
            .join(Topic, Concept.topic_id == Topic.id)
            .where(
                Topic.course_id == course_id,
                Question.is_active.is_(True),
            )
            .distinct()
            .options(selectinload(Question.concept_links).selectinload(QuestionConcept.concept))
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def count_for_concept(self, concept_id: str) -> int:
        """Count active questions linked to a concept."""
        stmt = (
            select(func.count(Question.id))
            .join(QuestionConcept, Question.id == QuestionConcept.question_id)
            .where(
                QuestionConcept.concept_id == concept_id,
                Question.is_active.is_(True),
            )
        )
        result = await self.session.execute(stmt)
        return result.scalar_one() or 0

    async def count_all(self) -> int:
        """Count total active questions in the question bank."""
        stmt = select(func.count(Question.id)).where(Question.is_active.is_(True))
        result = await self.session.execute(stmt)
        return result.scalar_one() or 0
