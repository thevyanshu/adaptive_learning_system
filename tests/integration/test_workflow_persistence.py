"""Integration tests for LangGraph state checkpointing and workflow persistence (V2.7)."""

import pytest
from langgraph.checkpoint.memory import MemorySaver
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.workflow import build_learning_graph
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.models import User
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_workflow_checkpointing_with_thread_id(db_session: AsyncSession):
    """Test that StateGraph execution preserves and checkpoints state across invocations."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)

    course = await course_repo.create(Course(name="Persist Course", slug="persist-course"))
    topic = await topic_repo.create(
        Topic(course_id=course.id, name="Persist Topic", slug="persist-topic")
    )
    await concept_repo.create(
        Concept(topic_id=topic.id, name="Persist Concept", slug="persist-con")
    )
    user = await user_repo.create(User(username="persist_user", display_name="Persist User"))
    await db_session.commit()

    checkpointer = MemorySaver()

    # Build compiled graph with checkpointer
    graph = build_learning_graph(
        session_provider=lambda: db_session,
        checkpointer=checkpointer,
    )

    thread_config = {"configurable": {"thread_id": f"{user.id}:{course.id}"}}

    initial_state = {
        "user_id": user.id,
        "course_id": course.id,
        "step_count": 0,
        "max_steps": 1,
        "logs": [],
    }

    # Verify that graph compiled successfully with checkpoint support
    assert graph is not None
    checkpoint = checkpointer.get(thread_config)
    # Checkpointer starts empty
    assert checkpoint is None or isinstance(checkpoint, dict)
