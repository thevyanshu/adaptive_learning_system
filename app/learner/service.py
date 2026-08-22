"""Learner service managing user creation, concept state hydration, mastery updates, and event logging."""

import logging
from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.repository import ConceptRepository, CourseRepository
from app.learner.events import LearningEventType
from app.learner.mastery import MasteryUpdateResult, evaluate_mastery_step
from app.learner.models import LearningEvent, User, UserConceptState
from app.learner.repository import (
    LearningEventRepository,
    UserConceptStateRepository,
    UserRepository,
)
from app.learner.schemas import (
    LearnerCourseProgressSchema,
    UserConceptStateResponseSchema,
)

logger = logging.getLogger(__name__)


class LearnerService:
    """Service orchestrating learner profiles, knowledge state initialization, evidence processing, and event logging."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.user_repo = UserRepository(session)
        self.state_repo = UserConceptStateRepository(session)
        self.event_repo = LearningEventRepository(session)
        self.course_repo = CourseRepository(session)
        self.concept_repo = ConceptRepository(session)

    async def get_or_create_user(
        self,
        username: str,
        display_name: str | None = None,
        email: str | None = None,
    ) -> User:
        """Find an existing user by username or register a new one."""
        user = await self.user_repo.get_by_username(username)
        if user is None:
            user = User(
                username=username,
                display_name=display_name or username.capitalize(),
                email=email,
                is_active=True,
            )
            await self.user_repo.create(user)
            await self.session.commit()
            logger.info(f"Registered new learner: {user.username} (id={user.id})")
        return user

    async def get_user_by_id(self, user_id: str) -> User | None:
        """Retrieve user profile by ID."""
        return await self.user_repo.get_by_id(user_id)

    async def get_user_by_username(self, username: str) -> User | None:
        """Retrieve user profile by username."""
        return await self.user_repo.get_by_username(username)

    async def get_concept_state(self, user_id: str, concept_id: str) -> UserConceptState:
        """Retrieve or initialize neutral state for a specific user and concept."""
        return await self.state_repo.get_or_create_neutral(user_id, concept_id)

    async def get_learner_course_progress(
        self,
        user_id: str,
        course_id: str,
    ) -> LearnerCourseProgressSchema:
        """Retrieve full course progress for a user, ensuring all course concepts are initialized."""
        course = await self.course_repo.get_by_id(course_id)
        if not course:
            raise ValueError(f"Course '{course_id}' not found")

        all_concepts = await self.concept_repo.list_by_course(course_id)
        persisted_states = await self.state_repo.list_by_user_and_course(user_id, course_id)
        state_map = {s.concept_id: s for s in persisted_states}

        concept_responses: list[UserConceptStateResponseSchema] = []
        total_mastery = 0.0
        mastered_count = 0
        learning_count = 0
        unlearned_count = 0

        for concept in all_concepts:
            state = state_map.get(concept.id)
            if state is None:
                # Initialize in-memory neutral state
                state = UserConceptState(
                    user_id=user_id,
                    concept_id=concept.id,
                    mastery=0.0,
                    confidence=0.3,
                    attempt_count=0,
                    correct_count=0,
                    status="unlearned",
                )
                state.concept = concept

            mastery_val = state.mastery
            total_mastery += mastery_val

            if state.status == "mastered":
                mastered_count += 1
            elif state.status in ("learning", "practicing", "needs_review"):
                learning_count += 1
            else:
                unlearned_count += 1

            concept_responses.append(
                UserConceptStateResponseSchema(
                    id=state.id or f"temp-{concept.id}",
                    user_id=user_id,
                    concept_id=concept.id,
                    concept_name=concept.name,
                    concept_slug=concept.slug,
                    mastery=state.mastery or 0.0,
                    recall_mastery=state.recall_mastery if state.recall_mastery is not None else 0.0,
                    application_mastery=state.application_mastery if state.application_mastery is not None else 0.0,
                    analysis_mastery=state.analysis_mastery if state.analysis_mastery is not None else 0.0,
                    confidence=state.confidence if state.confidence is not None else 0.3,
                    stability=state.stability if state.stability is not None else 1.0,
                    misconception_count=state.misconception_count if state.misconception_count is not None else 0,
                    attempt_count=state.attempt_count or 0,
                    correct_count=state.correct_count or 0,
                    last_assessed_at=state.last_assessed_at,
                    last_learned_at=state.last_learned_at,
                    status=state.status or "unlearned",
                )
            )

        avg_mastery = round(total_mastery / len(all_concepts), 3) if all_concepts else 0.0

        return LearnerCourseProgressSchema(
            user_id=user_id,
            course_id=course_id,
            course_name=course.name,
            total_concepts=len(all_concepts),
            mastered_concepts=mastered_count,
            learning_concepts=learning_count,
            unlearned_concepts=unlearned_count,
            average_mastery=avg_mastery,
            concept_states=concept_responses,
        )

    async def log_event(
        self,
        user_id: str,
        event_type: LearningEventType | str,
        course_id: str | None = None,
        topic_id: str | None = None,
        concept_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> LearningEvent:
        """Explicitly log a learning event into the audit trail."""
        event_type_str = (
            event_type.value if isinstance(event_type, LearningEventType) else str(event_type)
        )
        event = await self.event_repo.record_event(
            user_id=user_id,
            event_type=event_type_str,
            course_id=course_id,
            topic_id=topic_id,
            concept_id=concept_id,
            payload=payload or {},
        )
        await self.session.commit()
        return event

    async def get_user_events(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[LearningEvent]:
        """Retrieve recent events for a learner."""
        return await self.event_repo.list_for_user(user_id=user_id, limit=limit, offset=offset)

    async def record_evidence(
        self,
        user_id: str,
        concept_id: str,
        is_correct: bool,
        difficulty: float = 0.5,
        course_id: str | None = None,
        topic_id: str | None = None,
        question_id: str | None = None,
        response_time_ms: float | None = None,
    ) -> tuple[UserConceptState, MasteryUpdateResult]:
        """Apply an assessment observation, update concept mastery, and record audit events."""
        state = await self.state_repo.get_or_create_neutral(user_id, concept_id)
        mastery_before = state.mastery

        result = evaluate_mastery_step(
            current_mastery=state.mastery,
            current_confidence=state.confidence,
            attempt_count=state.attempt_count,
            correct_count=state.correct_count,
            is_correct=is_correct,
            difficulty=difficulty,
        )

        state.mastery = result.new_mastery
        state.confidence = result.new_confidence
        state.attempt_count = result.attempt_count
        state.correct_count = result.correct_count
        state.status = result.new_status
        state.last_assessed_at = datetime.now(UTC)

        await self.state_repo.save(state)

        # Log question_answered event
        evidence_payload = {
            "question_id": question_id,
            "is_correct": is_correct,
            "difficulty": difficulty,
            "mastery_before": mastery_before,
            "mastery_after": result.new_mastery,
            "delta_mastery": result.delta_mastery,
            "evidence_score": result.evidence_score,
            "new_status": result.new_status,
            "attempt_number": result.attempt_count,
            "response_time_ms": response_time_ms,
        }

        await self.event_repo.record_event(
            user_id=user_id,
            event_type=LearningEventType.QUESTION_ANSWERED.value,
            course_id=course_id,
            topic_id=topic_id,
            concept_id=concept_id,
            payload=evidence_payload,
        )

        # Log answer outcome event
        outcome_type = (
            LearningEventType.ANSWER_CORRECT.value
            if is_correct
            else LearningEventType.ANSWER_INCORRECT.value
        )
        await self.event_repo.record_event(
            user_id=user_id,
            event_type=outcome_type,
            course_id=course_id,
            topic_id=topic_id,
            concept_id=concept_id,
            payload={"is_correct": is_correct, "difficulty": difficulty},
        )

        await self.session.commit()

        logger.info(
            f"User {user_id} concept {concept_id}: updated mastery -> {result.new_mastery:.2f} "
            f"(status={result.new_status}, delta={result.delta_mastery:+.2f})"
        )

        return state, result

    async def record_lesson_view(
        self,
        user_id: str,
        concept_id: str,
        course_id: str | None = None,
        topic_id: str | None = None,
    ) -> UserConceptState:
        """Record that a lesson for a concept was viewed by the learner and emit event."""
        state = await self.state_repo.get_or_create_neutral(user_id, concept_id)
        state.last_learned_at = datetime.now(UTC)

        mastery_before = state.mastery
        if state.status == "unlearned":
            state.status = "learning"
            state.mastery = max(state.mastery, 0.20)

        await self.state_repo.save(state)

        # Log concept_learned event
        await self.event_repo.record_event(
            user_id=user_id,
            event_type=LearningEventType.CONCEPT_LEARNED.value,
            course_id=course_id,
            topic_id=topic_id,
            concept_id=concept_id,
            payload={
                "mastery_before": mastery_before,
                "mastery_after": state.mastery,
                "status": state.status,
            },
        )

        await self.session.commit()
        return state
