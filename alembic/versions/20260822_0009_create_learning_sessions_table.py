"""create learning sessions table

Revision ID: 0009_learning_sessions
Revises: 0008_user_goals
Create Date: 2026-08-22 07:19:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0009_learning_sessions"
down_revision: str | None = "0008_user_goals"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "learning_sessions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("time_budget_minutes", sa.Integer(), nullable=False, server_default="20"),
        sa.Column("used_minutes", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("planned_activities", sa.JSON(), nullable=False),
        sa.Column("completed_activities", sa.JSON(), nullable=False),
        sa.Column("is_completed", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_learning_sessions_user_id", "learning_sessions", ["user_id"])
    op.create_index("ix_learning_sessions_course_id", "learning_sessions", ["course_id"])
    op.create_index("ix_learning_sessions_is_completed", "learning_sessions", ["is_completed"])


def downgrade() -> None:
    op.drop_table("learning_sessions")
