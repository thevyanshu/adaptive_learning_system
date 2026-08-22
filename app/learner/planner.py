"""Learning session planner and time-budget optimization service (V3.1 & V3.2)."""

import logging
from datetime import UTC, datetime
from typing import Any

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.curriculum.activities import ActivitySelector
from app.curriculum.recommender import ConceptRecommender
from app.curriculum.repository import ConceptRepository
from app.learner.models import LearningSession, UserConceptState

logger = logging.getLogger(__name__)


class PlannedActivityItem(BaseModel):
    """Discrete planned activity within a learning session."""

    activity_id: str
    activity_type: str
    concept_id: str
    concept_name: str
    estimated_duration_minutes: int
    value_score: float
    is_completed: bool = False


class SessionPlanRequestSchema(BaseModel):
    """Request schema for creating a budgeted learning session."""

    user_id: str
    course_id: str
    time_budget_minutes: int = Field(default=20, ge=5, le=120)


class SessionPlannerService:
    """Service planning balanced, value-per-minute optimized learning sessions."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session
        self.recommender = ConceptRecommender(session)
        self.concept_repo = ConceptRepository(session)

    async def get_active_session(
        self,
        user_id: str,
        course_id: str,
    ) -> LearningSession | None:
        """Fetch ongoing incomplete session if one exists."""
        stmt = (
            select(LearningSession)
            .where(
                LearningSession.user_id == user_id,
                LearningSession.course_id == course_id,
                LearningSession.is_completed.is_(False),
            )
            .order_by(LearningSession.created_at.desc())
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def create_session_plan(
        self,
        user_id: str,
        course_id: str,
        time_budget_minutes: int = 20,
    ) -> LearningSession:
        """Generate a time-budgeted sequence of highest-value learning activities."""
        # 1. Check for existing active session to resume IF it matches requested budget
        active = await self.get_active_session(user_id, course_id)
        if active:
            if active.time_budget_minutes == time_budget_minutes:
                return active
            # If learner explicitly selects a different budget, archive previous active session
            active.is_completed = True
            await self.session.flush()

        # 2. Query recommended concepts with sufficient limit for larger budgets
        rec_limit = max(10, time_budget_minutes // 3)
        recs = await self.recommender.recommend_concepts(user_id, course_id, limit=rec_limit)
        unblocked_recs = [r for r in recs if not r.is_blocked]

        # 3. Query user concept states
        state_stmt = select(UserConceptState).where(UserConceptState.user_id == user_id)
        state_res = await self.session.execute(state_stmt)
        states = {s.concept_id: s for s in state_res.scalars().all()}

        planned: list[dict[str, Any]] = []
        allocated_minutes = 0

        for r in unblocked_recs:
            if allocated_minutes >= time_budget_minutes:
                break

            c_state = states.get(r.concept_id)
            recall = c_state.recall_mastery if c_state else 0.0
            app = c_state.application_mastery if c_state else 0.0
            analysis = c_state.analysis_mastery if c_state else 0.0
            conf = c_state.confidence if c_state else 0.5
            stability = c_state.stability if c_state else 1.0
            misc = c_state.misconception_count if c_state else 0

            # Select best activity for this concept
            act_desc = ActivitySelector.select_optimal_activity(
                recall_mastery=recall,
                application_mastery=app,
                analysis_mastery=analysis,
                confidence=conf,
                stability=stability,
                misconception_count=misc,
            )

            # Check if activity fits budget
            duration = min(
                act_desc.estimated_duration_minutes, time_budget_minutes - allocated_minutes
            )
            if duration <= 0:
                break

            # Calculate value-per-minute heuristic: V = concept_priority / estimated_duration
            vpm = round(r.score / max(1, duration), 3)

            activity_item = {
                "activity_id": f"act_{len(planned) + 1}",
                "activity_type": act_desc.activity_type.value,
                "concept_id": r.concept_id,
                "concept_name": r.concept_name,
                "estimated_duration_minutes": duration,
                "value_score": vpm,
                "is_completed": False,
                "rationale": act_desc.rationale,
            }

            planned.append(activity_item)
            allocated_minutes += duration

        learning_session = LearningSession(
            user_id=user_id,
            course_id=course_id,
            time_budget_minutes=time_budget_minutes,
            used_minutes=0,
            planned_activities=planned,
            completed_activities=[],
            is_completed=False,
        )
        self.session.add(learning_session)
        await self.session.flush()
        return learning_session

    async def complete_activity(
        self,
        session_id: str,
        activity_id: str,
        spent_minutes: int = 5,
    ) -> LearningSession | None:
        """Mark an activity as completed and update session progress."""
        stmt = select(LearningSession).where(LearningSession.id == session_id)
        result = await self.session.execute(stmt)
        ls = result.scalar_one_or_none()
        if not ls:
            return None

        # Update planned activity entry
        planned = list(ls.planned_activities)
        completed = list(ls.completed_activities)
        for act in planned:
            if act.get("activity_id") == activity_id:
                act["is_completed"] = True
                completed.append(act)
                break

        ls.planned_activities = planned
        ls.completed_activities = completed
        ls.used_minutes += spent_minutes

        # Check if all activities finished or budget exhausted
        all_done = all(act.get("is_completed", False) for act in planned)
        if all_done or ls.used_minutes >= ls.time_budget_minutes:
            ls.is_completed = True
            ls.completed_at = datetime.now(UTC)

        await self.session.flush()
        return ls
