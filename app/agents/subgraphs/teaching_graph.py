"""Teaching subgraph for pedagogical strategy selection and lesson delivery."""

import logging

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.nodes import teach_node
from app.agents.state import LearningWorkflowState

logger = logging.getLogger(__name__)


def create_teaching_subgraph(
    session_factory: async_sessionmaker[AsyncSession],
) -> StateGraph:
    """Construct teaching and lesson generation subgraph."""
    graph = StateGraph(LearningWorkflowState)

    async def teaching_step_node(state: LearningWorkflowState) -> dict:
        async with session_factory() as session:
            return await teach_node(state, session)

    graph.add_node("deliver_lesson", teaching_step_node)
    graph.set_entry_point("deliver_lesson")
    graph.add_edge("deliver_lesson", END)

    return graph.compile()
