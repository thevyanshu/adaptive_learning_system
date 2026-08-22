"""SQLAlchemy models for questions, question-concept mappings, and assessment attempts."""

from datetime import UTC, datetime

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

from app.curriculum.models import Concept, Course
from app.db.base import Base, TimestampMixin, UUIDMixin
from app.learner.models import User


class Question(Base, UUIDMixin, TimestampMixin):
    """Question item within the assessment question bank."""

    __tablename__ = "questions"

    prompt: Mapped[str] = mapped_column(Text, nullable=False)
    type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
        index=True,
        comment="'mcq', 'true_false', 'short_answer'",
    )
    difficulty: Mapped[float] = mapped_column(
        Float,
        default=0.5,
        nullable=False,
        index=True,
        comment="Difficulty score between 0.0 and 1.0",
    )
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[list[str]] = mapped_column(
        JSON,
        default=list,
        nullable=False,
        comment="Options for MCQ/TF questions",
    )
    explanation: Mapped[str] = mapped_column(Text, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    concept_links: Mapped[list["QuestionConcept"]] = relationship(
        "QuestionConcept",
        back_populates="question",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        CheckConstraint("difficulty >= 0.0 AND difficulty <= 1.0", name="ck_question_difficulty"),
    )

    @property
    def concepts(self) -> list[Concept]:
        """Convenience property to access associated concepts."""
        return [link.concept for link in self.concept_links if link.concept is not None]

    def __repr__(self) -> str:
        return f"<Question(id='{self.id}', type='{self.type}', diff={self.difficulty:.2f})>"


class QuestionConcept(Base, UUIDMixin, TimestampMixin):
    """Many-to-many relationship linking a question to curriculum concepts."""

    __tablename__ = "question_concepts"

    question_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    concept_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_primary: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
        comment="Indicates whether this concept is the primary topic tested by the question",
    )

    question: Mapped["Question"] = relationship("Question", back_populates="concept_links")
    concept: Mapped["Concept"] = relationship("Concept", lazy="selectin")

    __table_args__ = (UniqueConstraint("question_id", "concept_id", name="uq_question_concept"),)

    def __repr__(self) -> str:
        return (
            f"<QuestionConcept(question_id='{self.question_id}', concept_id='{self.concept_id}')>"
        )


class AssessmentAttempt(Base, UUIDMixin, TimestampMixin):
    """Tracks a learner's full assessment test session across selected concepts."""

    __tablename__ = "assessment_attempts"

    user_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    course_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    status: Mapped[str] = mapped_column(
        String(50),
        default="in_progress",
        nullable=False,
        index=True,
        comment="'in_progress', 'completed'",
    )
    score: Mapped[float] = mapped_column(
        Float,
        default=0.0,
        nullable=False,
        comment="Overall score percentage between 0.0 and 1.0",
    )
    total_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    correct_questions: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    user: Mapped["User"] = relationship("User", lazy="selectin")
    course: Mapped["Course"] = relationship("Course", lazy="selectin")
    question_attempts: Mapped[list["QuestionAttempt"]] = relationship(
        "QuestionAttempt",
        back_populates="assessment_attempt",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<AssessmentAttempt(id='{self.id}', user='{self.user_id}', "
            f"score={self.score:.2f}, status='{self.status}')>"
        )


class QuestionAttempt(Base, UUIDMixin):
    """Records an individual question response, verdict, and timing within an assessment session."""

    __tablename__ = "question_attempts"

    assessment_attempt_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("assessment_attempts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    question_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("questions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    concept_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    user_answer: Mapped[str] = mapped_column(Text, nullable=False)
    is_correct: Mapped[bool] = mapped_column(Boolean, nullable=False)
    score: Mapped[float] = mapped_column(
        Float,
        default=1.0,
        nullable=False,
        comment="Normalized score for this question (0.0 to 1.0)",
    )
    difficulty: Mapped[float] = mapped_column(Float, default=0.5, nullable=False)
    response_time_ms: Mapped[float] = mapped_column(Float, default=0.0, nullable=False)
    feedback: Mapped[str] = mapped_column(Text, default="", nullable=False)
    eval_method: Mapped[str] = mapped_column(
        String(50),
        default="deterministic",
        nullable=False,
        comment="'deterministic' or 'llm'",
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
        nullable=False,
        index=True,
    )

    assessment_attempt: Mapped["AssessmentAttempt"] = relationship(
        "AssessmentAttempt", back_populates="question_attempts"
    )
    question: Mapped["Question"] = relationship("Question", lazy="selectin")
    concept: Mapped["Concept"] = relationship("Concept", lazy="selectin")

    def __repr__(self) -> str:
        return (
            f"<QuestionAttempt(id='{self.id}', question_id='{self.question_id}', "
            f"correct={self.is_correct})>"
        )
