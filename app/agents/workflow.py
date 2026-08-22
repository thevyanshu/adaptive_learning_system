"""LangGraph StateGraph workflow construction and persistent runner for adaptive learning (V2.7)."""

import logging
from collections.abc import Callable
from typing import Any

from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession

from app.agents.nodes import (
    assess_node,
    evaluate_and_update_node,
    load_learner_state_node,
    select_concept_node,
    teach_node,
)
from app.agents.state import LearningWorkflowState
from app.assessment.evaluator import AssessmentEvaluator
from app.assessment.selector import QuestionSelector
from app.content.service import ContentService
from app.db.session import async_session_factory

logger = logging.getLogger(__name__)


def should_continue_learning(state: LearningWorkflowState) -> str:
    """Routing edge determining whether to continue teaching or finish session."""
    if state.get("is_finished", False):
        return END
    if state.get("step_count", 0) >= state.get("max_steps", 10):
        return END
    if not state.get("current_concept_id"):
        return END
    return "teach"


def should_loop_next_concept(state: LearningWorkflowState) -> str:
    """Routing edge after assessment evaluation: loop to next concept or exit."""
    if state.get("is_finished", False):
        return END
    if state.get("step_count", 0) >= state.get("max_steps", 10):
        return END
    return "select_concept"


def build_learning_graph(
    session_provider: Callable[[], AsyncSession] | None = None,
    content_service: ContentService | None = None,
    evaluator: AssessmentEvaluator | None = None,
    selector: QuestionSelector | None = None,
    checkpointer: BaseCheckpointSaver | None = None,
) -> Any:
    """Construct and compile the LangGraph learning workflow with optional state checkpointer."""
    workflow = StateGraph(LearningWorkflowState)

    # Node Wrappers binding session and services
    async def _load_state(state: LearningWorkflowState) -> dict:
        session_gen = session_provider or async_session_factory
        async with session_gen() as session:
            return await load_learner_state_node(state, session)

    async def _select_concept(state: LearningWorkflowState) -> dict:
        session_gen = session_provider or async_session_factory
        async with session_gen() as session:
            return await select_concept_node(state, session)

    async def _teach(state: LearningWorkflowState) -> dict:
        session_gen = session_provider or async_session_factory
        async with session_gen() as session:
            return await teach_node(state, session, content_service=content_service)

    async def _assess(state: LearningWorkflowState) -> dict:
        session_gen = session_provider or async_session_factory
        async with session_gen() as session:
            return await assess_node(state, session, selector=selector)

    async def _evaluate_and_update(state: LearningWorkflowState) -> dict:
        session_gen = session_provider or async_session_factory
        async with session_gen() as session:
            return await evaluate_and_update_node(state, session, evaluator=evaluator)

    # Add Nodes to Graph
    workflow.add_node("load_learner_state", _load_state)
    workflow.add_node("select_concept", _select_concept)
    workflow.add_node("teach", _teach)
    workflow.add_node("assess", _assess)
    workflow.add_node("evaluate_and_update", _evaluate_and_update)

    # Connect Edges
    workflow.add_edge(START, "load_learner_state")
    workflow.add_edge("load_learner_state", "select_concept")

    workflow.add_conditional_edges(
        "select_concept",
        should_continue_learning,
        {
            "teach": "teach",
            END: END,
        },
    )

    workflow.add_edge("teach", "assess")
    workflow.add_edge("assess", "evaluate_and_update")

    workflow.add_conditional_edges(
        "evaluate_and_update",
        should_loop_next_concept,
        {
            "select_concept": "select_concept",
            END: END,
        },
    )

    return workflow.compile(checkpointer=checkpointer)


class LearningWorkflowRunner:
    """High-level runner orchestrating interactive and persistent execution of the learning graph."""

    def __init__(
        self,
        session_factory: Callable[[], AsyncSession] | None = None,
        content_service: ContentService | None = None,
        evaluator: AssessmentEvaluator | None = None,
        checkpointer: BaseCheckpointSaver | None = None,
    ) -> None:
        self.session_factory = session_factory or async_session_factory
        self.content_service = content_service or ContentService()
        self.evaluator = evaluator or AssessmentEvaluator()
        self.checkpointer = checkpointer or MemorySaver()
        self.graph = build_learning_graph(
            session_provider=self.session_factory,
            content_service=self.content_service,
            evaluator=self.evaluator,
            checkpointer=self.checkpointer,
        )

    async def prepare_lesson_and_question(
        self,
        user_id: str,
        course_id: str,
        max_steps: int = 10,
    ) -> LearningWorkflowState:
        """Run through load -> select_concept -> teach -> assess and return state awaiting learner answer."""
        state: LearningWorkflowState = {
            "user_id": user_id,
            "course_id": course_id,
            "max_steps": max_steps,
            "step_count": 0,
            "logs": [],
        }

        async with self.session_factory() as session:
            loaded = await load_learner_state_node(state, session)
            state.update(loaded)

            selected = await select_concept_node(state, session)
            state.update(selected)

            if state.get("is_finished"):
                return state

            taught = await teach_node(state, session, content_service=self.content_service)
            state.update(taught)

            assessed = await assess_node(state, session)
            state.update(assessed)

        return state

    async def submit_answer_and_update(
        self,
        state: LearningWorkflowState,
        learner_answer: str,
        response_time_ms: float = 0.0,
    ) -> LearningWorkflowState:
        """Evaluate learner answer, update database mastery and logs, and return updated state."""
        state["learner_answer"] = learner_answer
        state["response_time_ms"] = response_time_ms

        async with self.session_factory() as session:
            updated = await evaluate_and_update_node(
                state,
                session,
                evaluator=self.evaluator,
            )
            state.update(updated)

        return state
