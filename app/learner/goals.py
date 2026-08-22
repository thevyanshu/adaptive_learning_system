"""Goal tracking, deadline calculation, and goal-aware priority service (V2.5)."""

import logging
from datetime import UTC, datetime

from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.learner.models import UserGoal

logger = logging.getLogger(__name__)


class UserGoalCreateSchema(BaseModel):
    """Schema for creating a learner goal."""

    user_id: str
    target_skill: str
    course_id: str | None = None
    target_date: datetime | None = None
    daily_time_minutes: int = Field(default=30, ge=5, le=360)
    priority: str = Field(default="HIGH", description="'URGENT', 'HIGH', 'MEDIUM', 'LOW'")


class GoalService:
    """Service managing learner goals and deadline urgency computations."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create_goal(self, data: UserGoalCreateSchema) -> UserGoal:
        """Create and persist a new learning goal."""
        goal = UserGoal(
            user_id=data.user_id,
            course_id=data.course_id,
            target_skill=data.target_skill,
            target_date=data.target_date,
            daily_time_minutes=data.daily_time_minutes,
            priority=data.priority,
            is_achieved=False,
        )
        self.session.add(goal)
        await self.session.flush()
        return goal

    async def list_active_goals(
        self,
        user_id: str,
        course_id: str | None = None,
    ) -> list[UserGoal]:
        """List active uncompleted goals for a user."""
        stmt = select(UserGoal).where(
            UserGoal.user_id == user_id,
            UserGoal.is_achieved.is_(False),
        )
        if course_id:
            stmt = stmt.where((UserGoal.course_id == course_id) | (UserGoal.course_id.is_(None)))

        result = await self.session.execute(stmt)
        return list(result.scalars().all())

    async def complete_goal(self, goal_id: str) -> bool:
        """Mark a goal as achieved."""
        stmt = select(UserGoal).where(UserGoal.id == goal_id)
        result = await self.session.execute(stmt)
        goal = result.scalar_one_or_none()
        if goal:
            goal.is_achieved = True
            await self.session.flush()
            return True
        return False

    def compute_goal_urgency_boost(self, goal: UserGoal) -> float:
        """Calculate recommendation score boost based on deadline proximity and priority."""
        boost = 0.15 if goal.priority in ("HIGH", "URGENT") else 0.05
        if goal.target_date:
            now = datetime.now(UTC)
            target = (
                goal.target_date
                if goal.target_date.tzinfo
                else goal.target_date.replace(tzinfo=UTC)
            )
            days_left = (target - now).total_seconds() / 86400.0
            if days_left <= 3:
                boost += 0.25  # High urgency boost for deadlines within 3 days
            elif days_left <= 7:
                boost += 0.15
        return boost
