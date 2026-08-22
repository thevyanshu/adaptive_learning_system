"""SQLAlchemy ORM models for Users, UserConceptState, LearningEvents, and UserMisconceptions."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.curriculum.models import Concept, Course, Topic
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
    events: Mapped[list["LearningEvent"]] = relationship(
        "LearningEvent",
        back_populates="user",
        cascade="all, delete-orphan",
        lazy="selectin",
    )
    misconceptions: Mapped[list["UserMisconception"]] = relationship(
        "UserMisconception",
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
            f"<UserConceptState(user='{self.user_id}', concept='{self.concept_id}', "
            f"mastery={self.mastery:.2f}, status='{self.status}')>"
        )


class LearningEvent(Base, UUIDMixin):
    """Immutable audit trail log of learning interactions, lessons viewed, and assessment results."""

    __tablename__ = "learning_events"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("courses.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    topic_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("topics.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    concept_id: Mapped[str | None] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    event_type: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Event identifier from LearningEventType",
    )
    payload: Mapped[dict[str, Any]] = mapped_column(
        JSON,
        default=dict,
        nullable=False,
        comment="Structured evidence metadata, assessment context, and response details",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    user: Mapped["User"] = relationship("User", back_populates="events")
    course: Mapped["Course | None"] = relationship("Course", lazy="selectin")
    topic: Mapped["Topic | None"] = relationship("Topic", lazy="selectin")
    concept: Mapped["Concept | None"] = relationship("Concept", lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<LearningEvent(id='{self.id}', type='{self.event_type}', "
            f"user_id='{self.user_id}', concept_id='{self.concept_id}')>"
        )


class UserMisconception(Base, UUIDMixin, TimestampMixin):
    """Tracks diagnosed misconceptions and mental model flaws exhibited by a learner."""

    __tablename__ = "user_misconceptions"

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
    misconception_tag: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        index=True,
        comment="Categorized taxonomy identifier (e.g. mental_model_error, syntax_confusion)",
    )
    description: Mapped[str] = mapped_column(Text, nullable=False)
    occurrence_count: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    confidence: Mapped[float] = mapped_column(Float, default=0.8, nullable=False)
    is_resolved: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    last_occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )

    user: Mapped["User"] = relationship("User", back_populates="misconceptions")
    concept: Mapped["Concept"] = relationship("Concept", lazy="selectin")

    __table_args__ = (
        UniqueConstraint(
            "user_id", "concept_id", "misconception_tag", name="uq_user_concept_misconception"
        ),
    )

    def __repr__(self) -> str:
        return (
            f"<UserMisconception(user='{self.user_id}', tag='{self.misconception_tag}', "
            f"count={self.occurrence_count}, resolved={self.is_resolved})>"
        )
