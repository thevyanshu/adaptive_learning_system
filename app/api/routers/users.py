"""User management endpoints."""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_db_session
from app.learner.models import User
from app.learner.repository import UserRepository
from app.learner.schemas import UserCreateSchema, UserResponseSchema

router = APIRouter(prefix="/users", tags=["Users"])


@router.post("", response_model=UserResponseSchema, status_code=status.HTTP_201_CREATED)
async def create_user(
    data: UserCreateSchema,
    session: AsyncSession = Depends(get_db_session),
) -> UserResponseSchema:
    """Register a new learner profile."""
    repo = UserRepository(session)
    existing = await repo.get_by_username(data.username)
    if existing:
        return UserResponseSchema.model_validate(existing)

    user = User(
        username=data.username,
        email=data.email,
        display_name=data.display_name,
    )
    created = await repo.create(user)
    await session.commit()
    return UserResponseSchema.model_validate(created)


@router.get("/{user_id}", response_model=UserResponseSchema)
async def get_user(
    user_id: str,
    session: AsyncSession = Depends(get_db_session),
) -> UserResponseSchema:
    """Retrieve learner profile by user ID."""
    repo = UserRepository(session)
    user = await repo.get_by_id(user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return UserResponseSchema.model_validate(user)
