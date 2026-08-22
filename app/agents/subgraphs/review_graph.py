"""Review subgraph for weak concepts and misconception remediation."""

import logging

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.state import LearningWorkflowState

logger = logging.getLogger(__name__)


def create_review_subgraph(
    session_factory: async_sessionmaker[AsyncSession],
) -> StateGraph:
    """Construct review and remediation subgraph."""
    graph = StateGraph(LearningWorkflowState)

    async def review_step_node(state: LearningWorkflowState) -> dict:
        logs = list(state.get("logs", []))
        concept_name = state.get("current_concept_name", "Concept")
        logs.append(f"Review session scheduled for '{concept_name}'.")
        return {"logs": logs}

    graph.add_node("review_step", review_step_node)
    graph.set_entry_point("review_step")
    graph.add_edge("review_step", END)

    return graph.compile()
