"""SQLAlchemy models for questions and question-concept mappings."""

from sqlalchemy import (
    JSON,
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.curriculum.models import Concept
from app.db.base import Base, TimestampMixin, UUIDMixin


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
