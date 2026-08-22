"""create learning events table

Revision ID: 0003_events
Revises: 0002_learner
Create Date: 2026-08-22 11:27:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0003_events"
down_revision: str | None = "0002_learner"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learning_events",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=True),
        sa.Column("topic_id", sa.String(length=36), nullable=True),
        sa.Column("concept_id", sa.String(length=36), nullable=True),
        sa.Column("event_type", sa.String(length=100), nullable=False),
        sa.Column("payload", sa.JSON(), nullable=False),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["topic_id"], ["topics.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_learning_events_id"), "learning_events", ["id"], unique=False)
    op.create_index(
        op.f("ix_learning_events_user_id"), "learning_events", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_learning_events_course_id"), "learning_events", ["course_id"], unique=False
    )
    op.create_index(
        op.f("ix_learning_events_topic_id"), "learning_events", ["topic_id"], unique=False
    )
    op.create_index(
        op.f("ix_learning_events_concept_id"), "learning_events", ["concept_id"], unique=False
    )
    op.create_index(
        op.f("ix_learning_events_event_type"), "learning_events", ["event_type"], unique=False
    )
    op.create_index(
        op.f("ix_learning_events_created_at"), "learning_events", ["created_at"], unique=False
    )


def downgrade() -> None:
    op.drop_table("learning_events")
