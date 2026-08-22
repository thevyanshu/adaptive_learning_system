"""Misconception detection, taxonomy categorization, and remediation engine (V1.6)."""

import logging
from datetime import UTC, datetime
from enum import Enum

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.learner.models import UserMisconception
from app.llm.client import GroqLLMService

logger = logging.getLogger(__name__)


class MisconceptionTaxonomy(str, Enum):
    """Categorized taxonomy of programming misconceptions."""

    MENTAL_MODEL_ERROR = "mental_model_error"  # e.g., variables as boxes instead of pointers
    SYNTAX_CONFUSION = "syntax_confusion"  # e.g., using = instead of ==
    SCOPE_MISUNDERSTANDING = "scope_misunderstanding"  # e.g., local vs global variables
    OFF_BY_ONE = "off_by_one"  # e.g., range(0, n) indices
    MUTABILITY_CONFUSION = "mutability_confusion"  # e.g., modifying tuples / default mutable args
    TYPE_MISMATCH = "type_mismatch"  # e.g., string + int concatenation


class MisconceptionDiagnosis(BaseModel):
    """Structured LLM diagnosis of learner misunderstanding."""

    misconception_tag: str = Field(
        description="Taxonomy tag e.g. mental_model_error, syntax_confusion, mutability_confusion"
    )
    description: str = Field(description="Clear explanation of the diagnosed misunderstanding")
    confidence: float = Field(
        ge=0.0, le=1.0, description="Confidence in this diagnosis (0.0 to 1.0)"
    )
    remediation_hint: str = Field(description="Targeted guidance to correct the misconception")


class MisconceptionService:
    """Service managing learner misconceptions and targeted remediation."""

    def __init__(
        self,
        session: AsyncSession,
        llm_service: GroqLLMService | None = None,
    ) -> None:
        self.session = session
        self.llm = llm_service or GroqLLMService()

    async def diagnose_and_record(
        self,
        user_id: str,
        concept_id: str,
        question_prompt: str,
        student_answer: str,
        correct_answer: str,
    ) -> UserMisconception | None:
        """Analyze an incorrect response, diagnose root misconception, and persist."""
        system_prompt = (
            "You are an expert computer science education diagnostician. "
            "Analyze the student's incorrect answer to identify their underlying conceptual flaw. "
            "Choose a standard taxonomy tag (mental_model_error, syntax_confusion, scope_misunderstanding, "
            "off_by_one, mutability_confusion, type_mismatch, or a concise custom identifier)."
        )
        prompt = (
            f"Question: {question_prompt}\n"
            f"Expected Answer: {correct_answer}\n"
            f"Student's Incorrect Answer: {student_answer}\n\n"
            "Diagnose the specific misconception behind this mistake."
        )

        try:
            diagnosis = await self.llm.generate_structured(
                prompt=prompt,
                response_model=MisconceptionDiagnosis,
                system_prompt=system_prompt,
            )
        except Exception as e:
            logger.warning(f"Failed to diagnose misconception via LLM: {e}")
            diagnosis = MisconceptionDiagnosis(
                misconception_tag="mental_model_error",
                description=f"Incorrect answer on concept {concept_id}.",
                confidence=0.7,
                remediation_hint="Review the foundational definitions and worked examples.",
            )

        # Check if this misconception already exists for the user on this concept
        stmt = select(UserMisconception).where(
            UserMisconception.user_id == user_id,
            UserMisconception.concept_id == concept_id,
            UserMisconception.misconception_tag == diagnosis.misconception_tag,
        )
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()

        now = datetime.now(UTC)
        if record:
            record.occurrence_count += 1
            record.confidence = min(1.0, record.confidence + 0.1)
            record.last_occurred_at = now
            record.is_resolved = False
            record.description = diagnosis.description
        else:
            record = UserMisconception(
                user_id=user_id,
                concept_id=concept_id,
                misconception_tag=diagnosis.misconception_tag,
                description=diagnosis.description,
                occurrence_count=1,
                confidence=diagnosis.confidence,
                is_resolved=False,
                last_occurred_at=now,
            )
            self.session.add(record)

        await self.session.flush()
        return record

    async def resolve_misconception(
        self,
        user_id: str,
        concept_id: str,
        misconception_tag: str,
    ) -> bool:
        """Mark a misconception as resolved after successful demonstration of mastery."""
        stmt = select(UserMisconception).where(
            UserMisconception.user_id == user_id,
            UserMisconception.concept_id == concept_id,
            UserMisconception.misconception_tag == misconception_tag,
        )
        result = await self.session.execute(stmt)
        record = result.scalar_one_or_none()
        if record:
            record.is_resolved = True
            await self.session.flush()
            return True
        return False

    async def list_unresolved(
        self,
        user_id: str,
        concept_id: str | None = None,
    ) -> list[UserMisconception]:
        """List active unresolved misconceptions for a learner."""
        stmt = select(UserMisconception).where(
            UserMisconception.user_id == user_id,
            UserMisconception.is_resolved.is_(False),
        )
        if concept_id:
            stmt = stmt.where(UserMisconception.concept_id == concept_id)

        stmt = stmt.order_by(UserMisconception.occurrence_count.desc())
        result = await self.session.execute(stmt)
        return list(result.scalars().all())
