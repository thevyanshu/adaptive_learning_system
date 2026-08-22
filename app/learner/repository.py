"""Repository layer for User and UserConceptState database persistence."""

from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.curriculum.models import Concept, Topic
from app.learner.models import User, UserConceptState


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

    async def list_all(self) -> Sequence[User]:
        """List all registered users."""
        stmt = select(User).order_by(User.created_at.desc())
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

    async def save(self, state: UserConceptState) -> UserConceptState:
        """Persist or update state."""
        self.session.add(state)
        await self.session.flush()
        return state
