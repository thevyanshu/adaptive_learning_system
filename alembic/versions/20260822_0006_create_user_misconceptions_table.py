"""create user misconceptions table

Revision ID: 20260822_0006
Revises: 20260822_0005
Create Date: 2026-08-22 07:05:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0006_user_misconceptions"
down_revision: str | None = "0005_assessment_engine"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "user_misconceptions",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("concept_id", sa.String(length=36), nullable=False),
        sa.Column("misconception_tag", sa.String(length=100), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("occurrence_count", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("confidence", sa.Float(), nullable=False, server_default="0.8"),
        sa.Column("is_resolved", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column(
            "last_occurred_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.text("CURRENT_TIMESTAMP"),
        ),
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
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "user_id", "concept_id", "misconception_tag", name="uq_user_concept_misconception"
        ),
    )
    op.create_index("ix_user_misconceptions_user_id", "user_misconceptions", ["user_id"])
    op.create_index("ix_user_misconceptions_concept_id", "user_misconceptions", ["concept_id"])
    op.create_index(
        "ix_user_misconceptions_misconception_tag", "user_misconceptions", ["misconception_tag"]
    )
    op.create_index("ix_user_misconceptions_is_resolved", "user_misconceptions", ["is_resolved"])


def downgrade() -> None:
    op.drop_table("user_misconceptions")
