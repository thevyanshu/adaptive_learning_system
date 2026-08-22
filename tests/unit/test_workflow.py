"""Unit tests for LangGraph learning workflow nodes, selection logic, and state transitions."""

import pytest
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.nodes import (
    load_learner_state_node,
    select_concept_node,
)
from app.agents.state import LearningWorkflowState
from app.agents.workflow import should_continue_learning, should_loop_next_concept
from app.curriculum.models import Concept, Course, Topic
from app.curriculum.repository import ConceptRepository, CourseRepository, TopicRepository
from app.learner.models import User
from app.learner.repository import UserRepository


@pytest.mark.asyncio
async def test_load_learner_state_node(db_session: AsyncSession):
    """Test load_learner_state_node populates concept mastery and status maps."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)

    user = await user_repo.create(User(username="wf_user", display_name="WF User"))
    course = await course_repo.create(Course(name="Course WF", slug="course-wf"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="Topic WF", slug="topic-wf"))
    concept = await concept_repo.create(Concept(topic_id=topic.id, name="Concept 1", slug="c1"))
    await db_session.commit()

    state: LearningWorkflowState = {
        "user_id": user.id,
        "course_id": course.id,
        "max_steps": 5,
        "logs": [],
    }

    result = await load_learner_state_node(state, db_session)
    assert concept.id in result["concept_mastery_map"]
    assert result["concept_status_map"][concept.id] == "unlearned"
    assert result["is_finished"] is False


@pytest.mark.asyncio
async def test_select_concept_node_prerequisite_ordering(db_session: AsyncSession):
    """Test select_concept_node prioritizes foundational concepts with 0 prerequisites."""
    course_repo = CourseRepository(db_session)
    topic_repo = TopicRepository(db_session)
    concept_repo = ConceptRepository(db_session)
    user_repo = UserRepository(db_session)

    user = await user_repo.create(User(username="wf_user2", display_name="WF User 2"))
    course = await course_repo.create(Course(name="Course DAG", slug="course-dag"))
    topic = await topic_repo.create(Topic(course_id=course.id, name="Topic DAG", slug="topic-dag"))
    c1 = await concept_repo.create(
        Concept(topic_id=topic.id, name="Foundational", slug="c-base", order_index=0)
    )
    c2 = await concept_repo.create(
        Concept(topic_id=topic.id, name="Advanced", slug="c-adv", order_index=1)
    )
    await db_session.commit()

    state: LearningWorkflowState = {
        "user_id": user.id,
        "course_id": course.id,
        "concept_mastery_map": {c1.id: 0.0, c2.id: 0.0},
        "concept_status_map": {c1.id: "unlearned", c2.id: "unlearned"},
        "step_count": 0,
        "max_steps": 5,
        "logs": [],
    }

    result = await select_concept_node(state, db_session)
    assert result["current_concept_id"] == c1.id
    assert "Foundational" in result["current_concept_name"]
    assert result["selection_reason"] is not None


def test_workflow_conditional_routing():
    """Test LangGraph conditional edge routing rules."""
    # Active state -> continue teaching
    active_state: LearningWorkflowState = {
        "is_finished": False,
        "step_count": 1,
        "max_steps": 5,
        "current_concept_id": "c1",
    }
    assert should_continue_learning(active_state) == "teach"
    assert should_loop_next_concept(active_state) == "select_concept"

    # Finished state -> END
    finished_state: LearningWorkflowState = {
        "is_finished": True,
        "step_count": 1,
        "max_steps": 5,
        "current_concept_id": "c1",
    }
    assert should_continue_learning(finished_state) == "__end__"
    assert should_loop_next_concept(finished_state) == "__end__"

    # Step limit reached -> END
    maxed_state: LearningWorkflowState = {
        "is_finished": False,
        "step_count": 5,
        "max_steps": 5,
        "current_concept_id": "c1",
    }
    assert should_continue_learning(maxed_state) == "__end__"
    assert should_loop_next_concept(maxed_state) == "__end__"
