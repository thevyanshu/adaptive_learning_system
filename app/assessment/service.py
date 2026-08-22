"""Assessment and Question services for question bank management, test sessions, and grading."""

import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import yaml
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.evaluator import AssessmentEvaluator
from app.assessment.generator import QuestionGenerator
from app.assessment.models import (
    AssessmentAttempt,
    Question,
    QuestionAttempt,
)
from app.assessment.repository import (
    AssessmentAttemptRepository,
    QuestionAttemptRepository,
    QuestionRepository,
)
from app.assessment.schemas import (
    AssessmentAttemptResponseSchema,
    AssessmentSummarySchema,
    EvaluationResult,
    GeneratedQuestionSchema,
    QuestionAttemptResponseSchema,
    QuestionCreateSchema,
    QuestionResponseSchema,
    QuestionType,
)
from app.assessment.selector import QuestionSelector
from app.curriculum.repository import ConceptRepository, CourseRepository
from app.learner.events import LearningEventType
from app.learner.mastery import MasteryUpdateResult
from app.learner.service import LearnerService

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
        for cid in schema.concept_ids:
            concept = await self.concept_repo.get_by_id(cid)
            if not concept:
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


class AssessmentService:
    """Service managing test sessions, question selection, answer grading, and mastery integration."""

    def __init__(
        self,
        session: AsyncSession,
        evaluator: AssessmentEvaluator | None = None,
        selector: QuestionSelector | None = None,
    ) -> None:
        self.session = session
        self.attempt_repo = AssessmentAttemptRepository(session)
        self.question_attempt_repo = QuestionAttemptRepository(session)
        self.question_repo = QuestionRepository(session)
        self.course_repo = CourseRepository(session)
        self.learner_service = LearnerService(session)
        self.evaluator = evaluator or AssessmentEvaluator()
        self.selector = selector or QuestionSelector(session)

    async def start_assessment_session(
        self,
        user_id: str,
        course_id: str,
        concept_ids: list[str] | None = None,
        question_count: int = 5,
    ) -> tuple[AssessmentAttempt, list[Question]]:
        """Initialize a new assessment attempt session and select questions."""
        course = await self.course_repo.get_by_id(course_id)
        if not course:
            raise ValueError(f"Course '{course_id}' not found")

        # Select questions matching learner mastery
        questions = await self.selector.select_questions_for_session(
            user_id=user_id,
            course_id=course_id,
            concept_ids=concept_ids,
            question_count=question_count,
        )

        if not questions and concept_ids:
            # Fallback 1: Broaden question selection across the entire course
            questions = await self.selector.select_questions_for_session(
                user_id=user_id,
                course_id=course_id,
                concept_ids=None,
                question_count=question_count,
            )

        if not questions:
            # Fallback 2: Retrieve any active questions
            all_q = await self.question_repo.list_active(limit=question_count)
            questions = list(all_q)

        if not questions:
            raise ValueError("No questions available in question bank")

        attempt = AssessmentAttempt(
            user_id=user_id,
            course_id=course_id,
            status="in_progress",
            score=0.0,
            total_questions=len(questions),
            correct_questions=0,
            started_at=datetime.now(UTC),
        )
        created_attempt = await self.attempt_repo.create(attempt)

        # Log assessment_started event
        await self.learner_service.log_event(
            user_id=user_id,
            event_type=LearningEventType.ASSESSMENT_STARTED,
            course_id=course_id,
            payload={
                "assessment_attempt_id": created_attempt.id,
                "question_count": len(questions),
                "concept_ids": concept_ids or [],
            },
        )

        await self.session.commit()
        return created_attempt, questions

    # Alias for API compatibility
    start_assessment = start_assessment_session

    async def submit_question_answer(
        self,
        assessment_attempt_id: str,
        question_id: str,
        user_answer: str,
        response_time_ms: float = 0.0,
    ) -> tuple[QuestionAttempt, EvaluationResult, MasteryUpdateResult]:
        """Grade a submitted question answer, persist attempt record, update mastery, and log events."""
        attempt = await self.attempt_repo.get_by_id(assessment_attempt_id)
        if not attempt:
            raise ValueError(f"Assessment attempt '{assessment_attempt_id}' not found")

        question = await self.question_repo.get_by_id(question_id)
        if not question:
            raise ValueError(f"Question '{question_id}' not found")

        # Identify primary concept ID for this question
        primary_concept_id = question.concept_links[0].concept_id if question.concept_links else ""

        # 1. Evaluate answer
        eval_result = await self.evaluator.evaluate_answer(question, user_answer)

        # 2. Persist QuestionAttempt
        q_attempt = QuestionAttempt(
            assessment_attempt_id=assessment_attempt_id,
            question_id=question_id,
            concept_id=primary_concept_id,
            user_answer=user_answer,
            is_correct=eval_result.is_correct,
            score=eval_result.score,
            difficulty=question.difficulty,
            response_time_ms=response_time_ms,
            feedback=eval_result.feedback,
            eval_method=eval_result.eval_method,
            created_at=datetime.now(UTC),
        )
        await self.question_attempt_repo.create(q_attempt)

        # 3. Update learner mastery and log question events
        _, mastery_result = await self.learner_service.record_evidence(
            user_id=attempt.user_id,
            concept_id=primary_concept_id,
            is_correct=eval_result.is_correct,
            difficulty=question.difficulty,
            course_id=attempt.course_id,
            question_id=question_id,
            response_time_ms=response_time_ms,
        )

        await self.session.commit()
        return q_attempt, eval_result, mastery_result

    async def complete_assessment_session(
        self,
        assessment_attempt_id: str,
    ) -> AssessmentSummarySchema:
        """Finalize an assessment attempt, calculate final score, and emit audit event."""
        attempt = await self.attempt_repo.get_by_id(assessment_attempt_id)
        if not attempt:
            raise ValueError(f"Assessment attempt '{assessment_attempt_id}' not found")

        q_attempts = await self.question_attempt_repo.list_for_assessment(assessment_attempt_id)

        total_questions = len(q_attempts)
        correct_questions = sum(1 for qa in q_attempts if qa.is_correct)
        final_score = round(correct_questions / total_questions, 3) if total_questions > 0 else 0.0

        attempt.status = "completed"
        attempt.total_questions = total_questions
        attempt.correct_questions = correct_questions
        attempt.score = final_score
        attempt.completed_at = datetime.now(UTC)

        await self.attempt_repo.save(attempt)

        # Log assessment_completed event
        await self.learner_service.log_event(
            user_id=attempt.user_id,
            event_type=LearningEventType.ASSESSMENT_COMPLETED,
            course_id=attempt.course_id,
            payload={
                "assessment_attempt_id": attempt.id,
                "total_questions": total_questions,
                "correct_questions": correct_questions,
                "score": final_score,
            },
        )

        await self.session.commit()

        # Compute duration
        duration_sec = (
            (attempt.completed_at - attempt.started_at).total_seconds()
            if attempt.completed_at and attempt.started_at
            else 0.0
        )

        return AssessmentSummarySchema(
            attempt_id=attempt.id,
            user_id=attempt.user_id,
            course_id=attempt.course_id,
            status=attempt.status,
            total_questions=total_questions,
            correct_questions=correct_questions,
            score_percentage=round(final_score * 100, 1),
            duration_seconds=round(duration_sec, 1),
            attempts=[
                QuestionAttemptResponseSchema(
                    id=qa.id,
                    assessment_attempt_id=qa.assessment_attempt_id,
                    question_id=qa.question_id,
                    concept_id=qa.concept_id,
                    user_answer=qa.user_answer,
                    is_correct=qa.is_correct,
                    score=qa.score,
                    difficulty=qa.difficulty,
                    response_time_ms=qa.response_time_ms,
                    feedback=qa.feedback,
                    eval_method=qa.eval_method,
                    created_at=qa.created_at,
                )
                for qa in q_attempts
            ],
        )

    async def get_attempt(
        self,
        assessment_attempt_id: str,
    ) -> AssessmentAttemptResponseSchema | None:
        """Fetch full details for an assessment attempt."""
        attempt = await self.attempt_repo.get_by_id(assessment_attempt_id)
        if not attempt:
            return None

        return AssessmentAttemptResponseSchema(
            id=attempt.id,
            user_id=attempt.user_id,
            course_id=attempt.course_id,
            status=attempt.status,
            score=attempt.score,
            total_questions=attempt.total_questions,
            correct_questions=attempt.correct_questions,
            started_at=attempt.started_at,
            completed_at=attempt.completed_at,
            question_attempts=[
                QuestionAttemptResponseSchema(
                    id=qa.id,
                    assessment_attempt_id=qa.assessment_attempt_id,
                    question_id=qa.question_id,
                    concept_id=qa.concept_id,
                    user_answer=qa.user_answer,
                    is_correct=qa.is_correct,
                    score=qa.score,
                    difficulty=qa.difficulty,
                    response_time_ms=qa.response_time_ms,
                    feedback=qa.feedback,
                    eval_method=qa.eval_method,
                    created_at=qa.created_at,
                )
                for qa in attempt.question_attempts
            ],
        )
