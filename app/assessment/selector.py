"""Adaptive and deterministic question selector tailored to learner knowledge state (V1.3)."""

import logging
from enum import Enum

from sqlalchemy import not_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.assessment.models import Question, QuestionAttempt, QuestionConcept
from app.curriculum.models import Concept
from app.learner.models import UserConceptState

logger = logging.getLogger(__name__)


class DifficultyBand(str, Enum):
    """Normalized difficulty tiers."""

    EASY = "EASY"  # 0.00 <= difficulty < 0.35
    MEDIUM = "MEDIUM"  # 0.35 <= difficulty < 0.70
    HARD = "HARD"  # 0.70 <= difficulty <= 1.00


def get_difficulty_band(difficulty: float) -> DifficultyBand:
    """Classify normalized difficulty into difficulty band."""
    if difficulty < 0.35:
        return DifficultyBand.EASY
    elif difficulty < 0.70:
        return DifficultyBand.MEDIUM
    return DifficultyBand.HARD


def calculate_adaptive_target_difficulty(
    learner_mastery: float,
    recent_correct_streak: int = 0,
    is_last_correct: bool | None = None,
    dampening: float = 0.85,
) -> float:
    """Calculate target difficulty with anti-oscillation dampening.

    Formula:
        base_target = clamp(learner_mastery + 0.10)
        adjustment = +0.10 if (streak >= 2 and is_last_correct) else -0.10 if is_last_correct is False else 0.0
        smoothed = dampening * base_target + (1 - dampening) * (base_target + adjustment)
    """
    base = max(0.20, min(0.90, learner_mastery + 0.10))

    adjustment = 0.0
    if is_last_correct is True and recent_correct_streak >= 2:
        adjustment = 0.10
    elif is_last_correct is False:
        adjustment = -0.10

    target = base + adjustment
    smoothed = (dampening * base) + ((1.0 - dampening) * target)
    return round(max(0.10, min(0.95, smoothed)), 2)


class QuestionSelector:
    """Selects targeted assessment questions based on concept priorities, mastery levels, and attempt history."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_recent_attempted_question_ids(
        self,
        user_id: str,
        limit: int = 15,
    ) -> set[str]:
        """Fetch IDs of questions recently attempted by this user to prevent immediate repetition."""
        stmt = (
            select(QuestionAttempt.question_id)
            .join(QuestionAttempt.assessment_attempt)
            .where(QuestionAttempt.assessment_attempt.has(user_id=user_id))
            .order_by(QuestionAttempt.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return set(result.scalars().all())

    async def select_question_for_concept(
        self,
        user_id: str,
        concept_id: str,
        target_mastery: float = 0.0,
        recent_correct_streak: int = 0,
        is_last_correct: bool | None = None,
        exclude_question_ids: set[str] | None = None,
    ) -> Question | None:
        """Select a single best-fit question for a concept matching target difficulty."""
        exclude_ids = exclude_question_ids or set()
        recent_ids = await self.get_recent_attempted_question_ids(user_id)
        all_excluded = exclude_ids.union(recent_ids)

        # 1. Query available questions for the concept
        base_stmt = (
            select(Question)
            .join(QuestionConcept, Question.id == QuestionConcept.question_id)
            .where(
                QuestionConcept.concept_id == concept_id,
                Question.is_active.is_(True),
            )
            .options(selectinload(Question.concept_links).selectinload(QuestionConcept.concept))
        )

        if all_excluded:
            base_stmt = base_stmt.where(not_(Question.id.in_(all_excluded)))

        result = await self.session.execute(base_stmt)
        available_questions = list(result.scalars().all())

        # If all questions for this concept were excluded due to recent history, relax recent exclusions
        if not available_questions:
            fallback_stmt = (
                select(Question)
                .join(QuestionConcept, Question.id == QuestionConcept.question_id)
                .where(
                    QuestionConcept.concept_id == concept_id,
                    Question.is_active.is_(True),
                )
                .options(selectinload(Question.concept_links).selectinload(QuestionConcept.concept))
            )
            if exclude_ids:
                fallback_stmt = fallback_stmt.where(not_(Question.id.in_(exclude_ids)))
            fb_res = await self.session.execute(fallback_stmt)
            available_questions = list(fb_res.scalars().all())

        if not available_questions:
            return None

        # 2. Compute adaptive target difficulty with anti-oscillation
        target_diff = calculate_adaptive_target_difficulty(
            learner_mastery=target_mastery,
            recent_correct_streak=recent_correct_streak,
            is_last_correct=is_last_correct,
        )

        def difficulty_distance(q: Question) -> float:
            return abs(q.difficulty - target_diff)

        available_questions.sort(key=difficulty_distance)
        return available_questions[0]

    async def select_questions_for_session(
        self,
        user_id: str,
        course_id: str,
        concept_ids: list[str] | None = None,
        question_count: int = 5,
    ) -> list[Question]:
        """Select a diverse sequence of questions across target concepts for an assessment session."""
        if not concept_ids:
            stmt = (
                select(Concept, UserConceptState)
                .outerjoin(
                    UserConceptState,
                    (Concept.id == UserConceptState.concept_id)
                    & (UserConceptState.user_id == user_id),
                )
                .where(Concept.topic.has(course_id=course_id))
            )
            result = await self.session.execute(stmt)
            pairs = result.all()

            def concept_urgency(
                pair: tuple[Concept, UserConceptState | None],
            ) -> tuple[float, float]:
                concept, state = pair
                if state is None:
                    return (0.0, 0.0)
                return (state.mastery, state.confidence)

            ranked_pairs = sorted(pairs, key=concept_urgency)
            selected_concept_ids = [p[0].id for p in ranked_pairs]
        else:
            selected_concept_ids = list(concept_ids)

        if not selected_concept_ids:
            return []

        selected_questions: list[Question] = []
        excluded_ids: set[str] = set()

        for idx in range(question_count):
            cid = selected_concept_ids[idx % len(selected_concept_ids)]

            state_stmt = select(UserConceptState).where(
                UserConceptState.user_id == user_id,
                UserConceptState.concept_id == cid,
            )
            state_res = await self.session.execute(state_stmt)
            c_state = state_res.scalar_one_or_none()
            target_mastery = c_state.mastery if c_state else 0.0

            q = await self.select_question_for_concept(
                user_id=user_id,
                concept_id=cid,
                target_mastery=target_mastery,
                exclude_question_ids=excluded_ids,
            )

            if q:
                selected_questions.append(q)
                excluded_ids.add(q.id)

        logger.info(
            f"Selected {len(selected_questions)} questions for user {user_id} across {len(selected_concept_ids)} concepts."
        )
        return selected_questions
