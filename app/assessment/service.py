"""Question service for question ingestion, validation, LLM generation, and repository orchestration."""

import logging
from collections.abc import Sequence
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.generator import QuestionGenerator
from app.assessment.models import Question
from app.assessment.repository import QuestionRepository
from app.assessment.schemas import (
    GeneratedQuestionSchema,
    QuestionCreateSchema,
    QuestionResponseSchema,
    QuestionType,
)
from app.curriculum.repository import ConceptRepository

logger = logging.getLogger(__name__)


class QuestionService:
    """Service managing question creation, ingestion from YAML, and on-demand LLM generation."""

    def __init__(
        self,
        session: AsyncSession,
        generator: QuestionGenerator | None = None,
    ) -> None:
        self.session = session
        self.question_repo = QuestionRepository(session)
        self.concept_repo = ConceptRepository(session)
        self.generator = generator or QuestionGenerator()

    async def create_question(self, schema: QuestionCreateSchema) -> Question:
        """Create, validate, and persist a single question."""
        # Verify concepts exist
        for cid in schema.concept_ids:
            concept = await self.concept_repo.get_by_id(cid)
            if not concept:
                # Also try looking up by slug if slug was passed
                concept = await self.concept_repo.get_by_slug(cid)
                if not concept:
                    raise ValueError(f"Referenced concept '{cid}' does not exist")

        question = Question(
            prompt=schema.prompt,
            type=schema.type.value,
            difficulty=schema.difficulty,
            answer=schema.answer,
            options=schema.options,
            explanation=schema.explanation,
            is_active=True,
        )

        created = await self.question_repo.create(question, schema.concept_ids)
        await self.session.commit()
        return created

    async def generate_and_save_questions_for_concept(
        self,
        concept_id: str,
        count: int = 3,
        target_difficulty: float = 0.5,
    ) -> list[Question]:
        """Generate questions using LLM for a concept and persist validated items."""
        concept = await self.concept_repo.get_by_id(concept_id)
        if not concept:
            raise ValueError(f"Concept '{concept_id}' not found")

        generated_schemas: list[
            GeneratedQuestionSchema
        ] = await self.generator.generate_questions_for_concept(
            concept_name=concept.name,
            concept_description=concept.description or concept.name,
            count=count,
            target_difficulty=target_difficulty,
        )

        persisted: list[Question] = []
        for gq in generated_schemas:
            create_schema = QuestionCreateSchema(
                prompt=gq.prompt,
                type=gq.type,
                difficulty=gq.difficulty,
                answer=gq.answer,
                options=gq.options,
                explanation=gq.explanation,
                concept_ids=[concept.id],
            )
            q = await self.create_question(create_schema)
            persisted.append(q)

        return persisted

    async def ingest_questions_from_file(self, file_path: str | Path) -> list[Question]:
        """Ingest and link questions from a YAML file."""
        path = Path(file_path)
        if not path.exists():
            raise FileNotFoundError(f"Question YAML file not found: {path.resolve()}")

        with path.open("r", encoding="utf-8") as f:
            data = yaml.safe_load(f)

        raw_questions: list[dict[str, Any]] = data.get("questions", [])
        ingested: list[Question] = []

        for q_data in raw_questions:
            # Resolve concept slugs to concept IDs
            concept_slugs: list[str] = q_data.get("concepts", [])
            concept_ids: list[str] = []

            for slug in concept_slugs:
                concept = await self.concept_repo.get_by_slug(slug)
                if concept:
                    concept_ids.append(concept.id)
                else:
                    logger.warning(f"Skipping unknown concept slug '{slug}' for question")

            if not concept_ids:
                logger.warning(
                    f"Skipping question with no valid concept links: {q_data.get('prompt')}"
                )
                continue

            q_type = QuestionType(q_data.get("type", "mcq"))
            create_schema = QuestionCreateSchema(
                prompt=q_data["prompt"],
                type=q_type,
                difficulty=float(q_data.get("difficulty", 0.5)),
                answer=str(q_data["answer"]),
                options=[str(opt) for opt in q_data.get("options", [])],
                explanation=q_data.get("explanation", "Standard explanation."),
                concept_ids=concept_ids,
            )

            question = await self.create_question(create_schema)
            ingested.append(question)

        logger.info(f"Ingested {len(ingested)} questions from {path.name}")
        return ingested

    async def get_questions_for_concept(
        self,
        concept_id: str,
        question_type: str | None = None,
        min_difficulty: float = 0.0,
        max_difficulty: float = 1.0,
        limit: int = 20,
    ) -> Sequence[Question]:
        """Retrieve active questions for a concept."""
        return await self.question_repo.list_by_concept(
            concept_id=concept_id,
            question_type=question_type,
            min_difficulty=min_difficulty,
            max_difficulty=max_difficulty,
            limit=limit,
        )

    async def get_question_by_id(self, question_id: str) -> QuestionResponseSchema | None:
        """Retrieve question by ID and return serialized response schema."""
        q = await self.question_repo.get_by_id(question_id)
        if not q:
            return None

        return QuestionResponseSchema(
            id=q.id,
            prompt=q.prompt,
            type=q.type,
            difficulty=q.difficulty,
            answer=q.answer,
            options=q.options,
            explanation=q.explanation,
            is_active=q.is_active,
            created_at=q.created_at,
            concept_ids=[link.concept_id for link in q.concept_links],
        )
