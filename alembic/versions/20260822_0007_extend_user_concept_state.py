"""extend user concept state with rich multidimensional mastery fields

Revision ID: 0007_extend_user_concept_state
Revises: 0006_user_misconceptions
Create Date: 2026-08-22 07:11:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0007_extend_user_concept_state"
down_revision: str | None = "0006_user_misconceptions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Add columns to user_concept_states
    with op.batch_alter_table("user_concept_states") as batch_op:
        batch_op.add_column(
            sa.Column("recall_mastery", sa.Float(), nullable=False, server_default="0.0")
        )
        batch_op.add_column(
            sa.Column("application_mastery", sa.Float(), nullable=False, server_default="0.0")
        )
        batch_op.add_column(
            sa.Column("analysis_mastery", sa.Float(), nullable=False, server_default="0.0")
        )
        batch_op.add_column(
            sa.Column("stability", sa.Float(), nullable=False, server_default="1.0")
        )
        batch_op.add_column(
            sa.Column("misconception_count", sa.Integer(), nullable=False, server_default="0")
        )


def downgrade() -> None:
    with op.batch_alter_table("user_concept_states") as batch_op:
        batch_op.drop_column("misconception_count")
        batch_op.drop_column("stability")
        batch_op.drop_column("analysis_mastery")
        batch_op.drop_column("application_mastery")
        batch_op.drop_column("recall_mastery")
