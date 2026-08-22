"""Diagnostic assessment service and returning learner detection."""

import logging
from datetime import UTC, datetime, timedelta

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.assessment.models import AssessmentAttempt, Question
from app.assessment.service import AssessmentService
from app.curriculum.models import Concept
from app.curriculum.repository import ConceptRepository
from app.learner.events import LearningEventType
from app.learner.models import LearningEvent, UserConceptState
from app.learner.service import LearnerService

logger = logging.getLogger(__name__)


class ReturningLearnerProfile(BaseModel):
    """Profile summarizing return detection and diagnostic recommendation."""

    user_id: str
    course_id: str
    is_returning: bool
    last_activity_at: datetime | None = None
    days_since_active: float = 0.0
    total_previous_events: int = 0
    weak_concept_ids: list[str] = Field(default_factory=list)
    stale_concept_ids: list[str] = Field(default_factory=list)
    needs_review_concept_ids: list[str] = Field(default_factory=list)
    is_diagnostic_recommended: bool = False
    diagnostic_reason: str | None = None


class DiagnosticCalibrationSummary(BaseModel):
    """Summary of diagnostic test results and calibrated knowledge state."""

    assessment_attempt_id: str
    user_id: str
    course_id: str
    total_questions: int
    correct_questions: int
    score_percentage: float
    calibrated_concept_ids: list[str] = Field(default_factory=list)
    recommended_concept_id: str | None = None


class DiagnosticService:
    """Service detecting returning learner context and managing diagnostic test sessions."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.learner_service = LearnerService(session)
        self.concept_repo = ConceptRepository(session)
        self.assessment_service = AssessmentService(session)

    async def detect_returning_learner(
        self,
        user_id: str,
        course_id: str,
        inactivity_threshold_days: float = 3.0,
    ) -> ReturningLearnerProfile:
        """Analyze past learner interactions to detect return status and knowledge staleness."""
        # 1. Check past events
        event_stmt = (
            select(LearningEvent)
            .where(
                LearningEvent.user_id == user_id,
                LearningEvent.course_id == course_id,
            )
            .order_by(LearningEvent.created_at.desc())
        )
        event_res = await self.session.execute(event_stmt)
        events = list(event_res.scalars().all())

        if not events:
            return ReturningLearnerProfile(
                user_id=user_id,
                course_id=course_id,
                is_returning=False,
                is_diagnostic_recommended=False,
            )

        last_activity_at = events[0].created_at
        if last_activity_at.tzinfo is None:
            last_activity_at = last_activity_at.replace(tzinfo=UTC)

        now = datetime.now(UTC)
        days_since_active = round((now - last_activity_at).total_seconds() / 86400.0, 2)

        # 2. Check concept states
        state_stmt = (
            select(UserConceptState)
            .join(Concept, UserConceptState.concept_id == Concept.id)
            .where(
                UserConceptState.user_id == user_id,
                Concept.topic.has(course_id=course_id),
            )
        )
        state_res = await self.session.execute(state_stmt)
        states = list(state_res.scalars().all())

        weak_concepts: list[str] = []
        stale_concepts: list[str] = []
        needs_review_concepts: list[str] = []

        stale_cutoff = now - timedelta(days=inactivity_threshold_days)

        for s in states:
            if s.status == "needs_review":
                needs_review_concepts.append(s.concept_id)
            elif s.attempt_count > 0 and s.mastery < 0.60:
                weak_concepts.append(s.concept_id)

            last_assessed = s.last_assessed_at
            if last_assessed is not None and last_assessed.tzinfo is None:
                last_assessed = last_assessed.replace(tzinfo=UTC)

            if last_assessed and last_assessed < stale_cutoff and s.status != "unlearned":
                stale_concepts.append(s.concept_id)

        # Diagnostic is recommended if user has been inactive for > threshold days, or has weak / review concepts
        is_recommended = (
            len(needs_review_concepts) > 0
            or len(weak_concepts) > 0
            or (days_since_active >= inactivity_threshold_days and len(states) >= 2)
        )

        reasons = []
        if needs_review_concepts:
            reasons.append(f"{len(needs_review_concepts)} concepts need review")
        if weak_concepts:
            reasons.append(f"{len(weak_concepts)} weak concepts identified")
        if days_since_active >= inactivity_threshold_days:
            reasons.append(f"inactive for {days_since_active:.1f} days")

        reason_str = "; ".join(reasons) if is_recommended else None

        return ReturningLearnerProfile(
            user_id=user_id,
            course_id=course_id,
            is_returning=True,
            last_activity_at=last_activity_at,
            days_since_active=days_since_active,
            total_previous_events=len(events),
            weak_concept_ids=weak_concepts,
            stale_concept_ids=stale_concepts,
            needs_review_concept_ids=needs_review_concepts,
            is_diagnostic_recommended=is_recommended,
            diagnostic_reason=reason_str,
        )

    async def build_diagnostic_assessment(
        self,
        user_id: str,
        course_id: str,
        question_count: int = 3,
    ) -> tuple[AssessmentAttempt, list[Question]]:
        """Construct a compact 3-5 question diagnostic assessment focusing on weak/stale concepts."""
        profile = await self.detect_returning_learner(user_id, course_id)

        target_concept_ids = (
            profile.needs_review_concept_ids + profile.weak_concept_ids + profile.stale_concept_ids
        )

        # Ensure uniqueness while preserving order
        unique_targets = list(dict.fromkeys(target_concept_ids))

        # If no weak/stale targets, pull first unmastered concepts in DAG order
        if not unique_targets:
            all_concepts = await self.concept_repo.list_by_course(course_id)
            unique_targets = [c.id for c in all_concepts[:question_count]]

        attempt, questions = await self.assessment_service.start_assessment_session(
            user_id=user_id,
            course_id=course_id,
            concept_ids=unique_targets[:question_count],
            question_count=min(question_count, len(unique_targets) or question_count),
        )

        return attempt, questions

    async def calibrate_knowledge_state(
        self,
        assessment_attempt_id: str,
    ) -> DiagnosticCalibrationSummary:
        """Finalize diagnostic assessment and calibrate learner knowledge state."""
        summary = await self.assessment_service.complete_assessment_session(assessment_attempt_id)

        calibrated_ids = list({qa.concept_id for qa in summary.attempts})

        # Emit diagnostic completion audit event
        await self.learner_service.log_event(
            user_id=summary.user_id,
            event_type=LearningEventType.ASSESSMENT_COMPLETED,
            course_id=summary.course_id,
            payload={
                "type": "diagnostic_assessment",
                "attempt_id": assessment_attempt_id,
                "score_percentage": summary.score_percentage,
                "calibrated_concepts": calibrated_ids,
            },
        )

        return DiagnosticCalibrationSummary(
            assessment_attempt_id=summary.attempt_id,
            user_id=summary.user_id,
            course_id=summary.course_id,
            total_questions=summary.total_questions,
            correct_questions=summary.correct_questions,
            score_percentage=summary.score_percentage,
            calibrated_concept_ids=calibrated_ids,
        )
