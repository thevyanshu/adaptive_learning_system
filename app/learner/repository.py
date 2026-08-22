"""Repository layer for User, UserConceptState, and LearningEvent database persistence."""

from collections.abc import Sequence
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.curriculum.models import Concept, Topic
from app.learner.models import LearningEvent, User, UserConceptState


class UserRepository:
    """Repository managing User entity persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def create(self, user: User) -> User:
        """Create and persist a new user."""
        self.session.add(user)
        await self.session.flush()
        return user

    async def get_by_id(self, user_id: str) -> User | None:
        """Retrieve user by ID."""
        stmt = select(User).where(User.id == user_id).options(selectinload(User.concept_states))
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> User | None:
        """Retrieve user by username."""
        stmt = (
            select(User).where(User.username == username).options(selectinload(User.concept_states))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def list_all(self, limit: int = 100) -> Sequence[User]:
        """List registered users."""
        stmt = select(User).order_by(User.created_at.desc()).limit(limit)
        result = await self.session.execute(stmt)
        return result.scalars().all()


class UserConceptStateRepository:
    """Repository managing UserConceptState persistence."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, user_id: str, concept_id: str) -> UserConceptState | None:
        """Retrieve state for a specific user and concept."""
        stmt = (
            select(UserConceptState)
            .where(
                UserConceptState.user_id == user_id,
                UserConceptState.concept_id == concept_id,
            )
            .options(selectinload(UserConceptState.concept))
        )
        result = await self.session.execute(stmt)
        return result.scalar_one_or_none()

    async def get_by_user_and_concept(
        self,
        user_id: str,
        concept_id: str,
    ) -> UserConceptState | None:
        """Alias for get(user_id, concept_id)."""
        return await self.get(user_id, concept_id)

    async def get_or_create_neutral(self, user_id: str, concept_id: str) -> UserConceptState:
        """Retrieve existing concept state, or initialize and return a neutral state."""
        state = await self.get(user_id, concept_id)
        if state is None:
            state = UserConceptState(
                user_id=user_id,
                concept_id=concept_id,
                mastery=0.0,
                confidence=0.3,
                attempt_count=0,
                correct_count=0,
                status="unlearned",
            )
            self.session.add(state)
            await self.session.flush()
        return state

    async def list_by_user_and_course(
        self,
        user_id: str,
        course_id: str,
    ) -> Sequence[UserConceptState]:
        """List all tracked concept states for a user in a given course."""
        stmt = (
            select(UserConceptState)
            .join(Concept, UserConceptState.concept_id == Concept.id)
            .join(Topic, Concept.topic_id == Topic.id)
            .where(
                UserConceptState.user_id == user_id,
                Topic.course_id == course_id,
            )
            .options(selectinload(UserConceptState.concept))
            .order_by(Topic.order_index, Concept.order_index)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def create(self, state: UserConceptState) -> UserConceptState:
        """Create and persist new user concept state."""
        return await self.save(state)

    async def save(self, state: UserConceptState) -> UserConceptState:
        """Persist or update state."""
        self.session.add(state)
        await self.session.flush()
        return state


class LearningEventRepository:
    """Repository managing immutable LearningEvent audit trail."""

    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def record_event(
        self,
        user_id: str,
        event_type: str,
        course_id: str | None = None,
        topic_id: str | None = None,
        concept_id: str | None = None,
        payload: dict[str, Any] | None = None,
    ) -> LearningEvent:
        """Create and persist a discrete learning interaction event."""
        event = LearningEvent(
            user_id=user_id,
            event_type=event_type,
            course_id=course_id,
            topic_id=topic_id,
            concept_id=concept_id,
            payload=payload or {},
            created_at=datetime.now(UTC),
        )
        self.session.add(event)
        await self.session.flush()
        return event

    async def list_for_user(
        self,
        user_id: str,
        limit: int = 50,
        offset: int = 0,
    ) -> Sequence[LearningEvent]:
        """Retrieve recent events for a user ordered by timestamp descending."""
        stmt = (
            select(LearningEvent)
            .where(LearningEvent.user_id == user_id)
            .order_by(LearningEvent.created_at.desc())
            .limit(limit)
            .offset(offset)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_for_user_and_concept(
        self,
        user_id: str,
        concept_id: str,
        limit: int = 50,
    ) -> Sequence[LearningEvent]:
        """Retrieve events for a user on a specific concept."""
        stmt = (
            select(LearningEvent)
            .where(
                LearningEvent.user_id == user_id,
                LearningEvent.concept_id == concept_id,
            )
            .order_by(LearningEvent.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()

    async def list_for_user_and_course(
        self,
        user_id: str,
        course_id: str,
        limit: int = 100,
    ) -> Sequence[LearningEvent]:
        """Retrieve events for a user within a specific course."""
        stmt = (
            select(LearningEvent)
            .where(
                LearningEvent.user_id == user_id,
                LearningEvent.course_id == course_id,
            )
            .order_by(LearningEvent.created_at.desc())
            .limit(limit)
        )
        result = await self.session.execute(stmt)
        return result.scalars().all()
