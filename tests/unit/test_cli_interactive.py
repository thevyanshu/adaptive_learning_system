"""Unit tests for CLI interactive session rendering, progress formatting, and commands."""

import pytest
from rich.console import Console
from sqlalchemy.ext.asyncio import AsyncSession

from app.cli.interactive import (
    InteractiveLearningSession,
    get_status_color,
    render_progress_bar,
)
from app.curriculum.models import Course
from app.learner.models import User
from app.learner.repository import UserRepository
from app.learner.schemas import (
    LearnerCourseProgressSchema,
    UserConceptStateResponseSchema,
)


def test_render_progress_bar():
    """Test progress bar formatting across percentages."""
    assert "0%" in render_progress_bar(0.0)
    assert "50%" in render_progress_bar(0.5)
    assert "100%" in render_progress_bar(1.0)
    assert "██████████" in render_progress_bar(1.0)


def test_get_status_color():
    """Test color formatting lookup."""
    assert "green" in get_status_color("mastered")
    assert "cyan" in get_status_color("practicing")
    assert "red" in get_status_color("needs_review")
    assert "yellow" in get_status_color("learning")


def test_render_knowledge_dashboard():
    """Test rendering the knowledge dashboard without exception."""
    mock_console = Console(record=True)
    session_engine = InteractiveLearningSession(console_instance=mock_console)

    user = User(username="test_user", display_name="Test User")
    course = Course(name="Test Python", slug="test-py")

    progress = LearnerCourseProgressSchema(
        user_id="u1",
        course_id="c1",
        course_name="Test Python",
        total_concepts=2,
        mastered_concepts=1,
        learning_concepts=0,
        unlearned_concepts=1,
        average_mastery=0.85,
        concept_states=[
            UserConceptStateResponseSchema(
                id="state1",
                user_id="u1",
                concept_id="con1",
                concept_name="Variables",
                concept_slug="variables",
                mastery=0.85,
                confidence=0.8,
                attempt_count=3,
                correct_count=3,
                last_assessed_at=None,
                last_learned_at=None,
                status="mastered",
            )
        ],
    )

    session_engine.render_knowledge_dashboard(progress, user, course)
    output = mock_console.export_text()
    assert "Variables" in output
    assert "MASTERED" in output
    assert "85%" in output


@pytest.mark.asyncio
async def test_select_or_create_user(db_session: AsyncSession):
    """Test select_or_create_user with username override."""
    session_engine = InteractiveLearningSession()

    class TestSessionFactory:
        def __call__(self):
            return self

        async def __aenter__(self):
            return db_session

        async def __aexit__(self, exc_type, exc_val, exc_tb):
            pass

    session_engine.session_factory = TestSessionFactory()

    user_repo = UserRepository(db_session)
    await user_repo.create(User(username="cli_learner", display_name="CLI Learner"))
    await db_session.commit()

    retrieved = await session_engine.select_or_create_user(username_override="cli_learner")
    assert retrieved.username == "cli_learner"
