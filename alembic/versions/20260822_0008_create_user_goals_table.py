"""create user goals table

Revision ID: 0008_user_goals
Revises: 0007_extend_user_concept_state
Create Date: 2026-08-22 07:13:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0008_user_goals"
down_revision: str | None = "0007_extend_user_concept_state"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_goals",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=True),
        sa.Column("target_skill", sa.String(length=255), nullable=False),
        sa.Column("target_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("daily_time_minutes", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("priority", sa.String(length=50), nullable=False, server_default="HIGH"),
        sa.Column("is_achieved", sa.Boolean(), nullable=False, server_default="false"),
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
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_user_goals_user_id", "user_goals", ["user_id"])
    op.create_index("ix_user_goals_course_id", "user_goals", ["course_id"])
    op.create_index("ix_user_goals_is_achieved", "user_goals", ["is_achieved"])


def downgrade() -> None:
    op.drop_table("user_goals")
