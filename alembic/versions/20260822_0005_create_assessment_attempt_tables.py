"""create assessment attempt tables

Revision ID: 0005_assessment_engine
Revises: 0004_questions
Create Date: 2026-08-22 11:40:00.000000

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "0005_assessment_engine"
down_revision: str | None = "0004_questions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # 1. Assessment Attempts Table
    op.create_table(
        "assessment_attempts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("user_id", sa.String(length=36), nullable=False),
        sa.Column("course_id", sa.String(length=36), nullable=False),
        sa.Column("status", sa.String(length=50), nullable=False, server_default="in_progress"),
        sa.Column("score", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("total_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("correct_questions", sa.Integer(), nullable=False, server_default="0"),
        sa.Column(
            "started_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(["course_id"], ["courses.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_assessment_attempts_id"), "assessment_attempts", ["id"], unique=False)
    op.create_index(
        op.f("ix_assessment_attempts_user_id"), "assessment_attempts", ["user_id"], unique=False
    )
    op.create_index(
        op.f("ix_assessment_attempts_course_id"), "assessment_attempts", ["course_id"], unique=False
    )
    op.create_index(
        op.f("ix_assessment_attempts_status"), "assessment_attempts", ["status"], unique=False
    )

    # 2. Question Attempts Table
    op.create_table(
        "question_attempts",
        sa.Column("id", sa.String(length=36), nullable=False),
        sa.Column("assessment_attempt_id", sa.String(length=36), nullable=False),
        sa.Column("question_id", sa.String(length=36), nullable=False),
        sa.Column("concept_id", sa.String(length=36), nullable=False),
        sa.Column("user_answer", sa.Text(), nullable=False),
        sa.Column("is_correct", sa.Boolean(), nullable=False),
        sa.Column("score", sa.Float(), nullable=False, server_default="1.0"),
        sa.Column("difficulty", sa.Float(), nullable=False, server_default="0.5"),
        sa.Column("response_time_ms", sa.Float(), nullable=False, server_default="0.0"),
        sa.Column("feedback", sa.Text(), nullable=False, server_default=""),
        sa.Column(
            "eval_method", sa.String(length=50), nullable=False, server_default="deterministic"
        ),
        sa.Column(
            "created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.ForeignKeyConstraint(
            ["assessment_attempt_id"], ["assessment_attempts.id"], ondelete="CASCADE"
        ),
        sa.ForeignKeyConstraint(["concept_id"], ["concepts.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["question_id"], ["questions.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_question_attempts_id"), "question_attempts", ["id"], unique=False)
    op.create_index(
        op.f("ix_question_attempts_assessment_attempt_id"),
        "question_attempts",
        ["assessment_attempt_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_question_attempts_question_id"), "question_attempts", ["question_id"], unique=False
    )
    op.create_index(
        op.f("ix_question_attempts_concept_id"), "question_attempts", ["concept_id"], unique=False
    )


def downgrade() -> None:
    op.drop_table("question_attempts")
    op.drop_table("assessment_attempts")
