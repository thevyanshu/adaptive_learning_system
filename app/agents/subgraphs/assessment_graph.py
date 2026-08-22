"""Assessment subgraph for question selection, answer collection, and grading."""

import logging

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.nodes import assess_node, evaluate_and_update_node
from app.agents.state import LearningWorkflowState

logger = logging.getLogger(__name__)


def create_assessment_subgraph(
    session_factory: async_sessionmaker[AsyncSession],
) -> StateGraph:
    """Construct assessment and grading evaluation subgraph."""
    graph = StateGraph(LearningWorkflowState)

    async def select_question_step(state: LearningWorkflowState) -> dict:
        async with session_factory() as session:
            return await assess_node(state, session)

    async def grade_answer_step(state: LearningWorkflowState) -> dict:
        async with session_factory() as session:
            return await evaluate_and_update_node(state, session)

    graph.add_node("select_question", select_question_step)
    graph.add_node("grade_answer", grade_answer_step)

    graph.set_entry_point("select_question")
    graph.add_edge("select_question", "grade_answer")
    graph.add_edge("grade_answer", END)

    return graph.compile()
