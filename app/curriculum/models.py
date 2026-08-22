"""SQLAlchemy ORM models for courses, topics, concepts, and prerequisite dependencies."""

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin, UUIDMixin


class Course(Base, UUIDMixin, TimestampMixin):
    """Course entity representing a structured learning curriculum."""

    __tablename__ = "courses"

    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    version: Mapped[str] = mapped_column(String(50), default="1.0.0", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    topics: Mapped[list["Topic"]] = relationship(
        "Topic",
        back_populates="course",
        cascade="all, delete-orphan",
        order_by="Topic.order_index",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return f"<Course(id='{self.id}', name='{self.name}', slug='{self.slug}')>"


class Topic(Base, UUIDMixin, TimestampMixin):
    """Topic entity representing a logical group of concepts within a course."""

    __tablename__ = "topics"

    course_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("courses.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    course: Mapped["Course"] = relationship("Course", back_populates="topics", lazy="selectin")
    concepts: Mapped[list["Concept"]] = relationship(
        "Concept",
        back_populates="topic",
        cascade="all, delete-orphan",
        order_by="Concept.order_index",
        lazy="selectin",
    )

    __table_args__ = (UniqueConstraint("course_id", "slug", name="uq_topic_course_slug"),)

    def __repr__(self) -> str:
        return f"<Topic(id='{self.id}', name='{self.name}', slug='{self.slug}')>"


class Concept(Base, UUIDMixin, TimestampMixin):
    """Concept entity representing an atomic unit of knowledge to learn and assess."""

    __tablename__ = "concepts"

    topic_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("topics.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    slug: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str] = mapped_column(Text, default="", nullable=False)
    difficulty_estimate: Mapped[float] = mapped_column(
        Float,
        default=0.3,
        nullable=False,
        comment="Normalized difficulty estimate between 0.0 and 1.0",
    )
    order_index: Mapped[int] = mapped_column(Integer, default=0, nullable=False)

    topic: Mapped["Topic"] = relationship("Topic", back_populates="concepts", lazy="selectin")

    # Prerequisites: concepts that MUST be known before learning this concept
    prerequisite_associations: Mapped[list["ConceptDependency"]] = relationship(
        "ConceptDependency",
        foreign_keys="[ConceptDependency.concept_id]",
        back_populates="concept",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    # Dependents: concepts that DEPEND on this concept
    dependent_associations: Mapped[list["ConceptDependency"]] = relationship(
        "ConceptDependency",
        foreign_keys="[ConceptDependency.prerequisite_id]",
        back_populates="prerequisite",
        cascade="all, delete-orphan",
        lazy="selectin",
    )

    __table_args__ = (
        UniqueConstraint("topic_id", "slug", name="uq_concept_topic_slug"),
        CheckConstraint(
            "difficulty_estimate >= 0.0 AND difficulty_estimate <= 1.0",
            name="ck_concept_difficulty_range",
        ),
    )

    @property
    def direct_prerequisites(self) -> list["Concept"]:
        """Return the list of direct prerequisite Concept objects."""
        return [
            assoc.prerequisite for assoc in self.prerequisite_associations if assoc.prerequisite
        ]

    @property
    def prerequisites(self) -> list["Concept"]:
        """Alias for direct_prerequisites."""
        return self.direct_prerequisites

    @property
    def direct_dependents(self) -> list["Concept"]:
        """Return the list of direct dependent Concept objects."""
        return [assoc.concept for assoc in self.dependent_associations if assoc.concept]

    @property
    def difficulty(self) -> float:
        """Alias for difficulty_estimate."""
        return self.difficulty_estimate

    def __repr__(self) -> str:
        return (
            f"<Concept(id='{self.id}', name='{self.name}', slug='{self.slug}', "
            f"difficulty={self.difficulty_estimate})>"
        )


class ConceptDependency(Base, UUIDMixin, TimestampMixin):
    """Directed dependency relationship where `concept` requires `prerequisite`."""

    __tablename__ = "concept_dependencies"

    concept_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    prerequisite_id: Mapped[str] = mapped_column(
        String(36),
        ForeignKey("concepts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    strength: Mapped[str] = mapped_column(
        String(50),
        default="required",
        nullable=False,
        comment="'required' or 'recommended'",
    )

    concept: Mapped["Concept"] = relationship(
        "Concept",
        foreign_keys=[concept_id],
        back_populates="prerequisite_associations",
    )
    prerequisite: Mapped["Concept"] = relationship(
        "Concept",
        foreign_keys=[prerequisite_id],
        back_populates="dependent_associations",
    )

    __table_args__ = (
        UniqueConstraint("concept_id", "prerequisite_id", name="uq_concept_prerequisite"),
        CheckConstraint("concept_id != prerequisite_id", name="ck_concept_not_self_prerequisite"),
    )

    def __repr__(self) -> str:
        return (
            f"<ConceptDependency(concept_id='{self.concept_id}', "
            f"prerequisite_id='{self.prerequisite_id}', strength='{self.strength}')>"
        )
