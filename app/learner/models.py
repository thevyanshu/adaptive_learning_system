"""SQLAlchemy ORM models for Users and UserConceptState."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.curriculum.models import Concept
from app.db.base import Base, TimestampMixin, UUIDMixin


class User(Base, UUIDMixin, TimestampMixin):
    """User entity representing a learner on the platform."""

    __tablename__ = "users"

    username: Mapped[str] = mapped_column(String(100), unique=True, index=True, nullable=False)
    email: Mapped[str | None] = mapped_column(String(255), unique=True, index=True, nullable=True)
    display_name: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    concept_states: Mapped[list["UserConceptState"]] = relationship(
        "UserConceptState",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<User(id='{self.id}', username='{self.username}')>"


class UserConceptState(Base, UUIDMixin, TimestampMixin):
    """Tracks learner knowledge state, mastery, confidence, and interaction history for a concept."""

    __tablename__ = "user_concept_states"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    concept_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    mastery: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
        comment="Estimated concept mastery between 0.0 (none) and 1.0 (complete mastery)",
    )
    confidence: Mapped[float] = mapped_column(
        Float,
        default=0.5,
        nullable=False,
        comment="Statistical confidence / stability in the mastery score between 0.0 and 1.0",
    )
    attempt_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    last_assessed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_learned_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    status: Mapped[str] = mapped_column(
        String(50),
        default="unlearned",
        nullable=False,
        comment="'unlearned', 'learning', 'practicing', 'mastered', 'needs_review'",
    )

    user: Mapped["User"] = relationship("User", back_populates="concept_states")
    concept: Mapped["Concept"] = relationship("Concept", lazy="selectin")

    __table_args__ = (
        UniqueConstraint("user_id", "concept_id", name="uq_user_concept_state"),
        CheckConstraint("mastery >= 0.0 AND mastery <= 1.0", name="ck_mastery_range"),
        CheckConstraint("confidence >= 0.0 AND confidence <= 1.0", name="ck_confidence_range"),
    )

    def __repr__(self) -> str:
        return (
            f"<UserConceptState(user_id='{self.user_id}', concept_id='{self.concept_id}', "
            f"mastery={self.mastery:.2f}, status='{self.status}')>"
        )
