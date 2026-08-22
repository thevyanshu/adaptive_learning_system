"""Diagnostic subgraph for returning learner detection and calibration."""

import logging

from langgraph.graph import END, StateGraph
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.agents.state import LearningWorkflowState
from app.learner.diagnostic import DiagnosticService

logger = logging.getLogger(__name__)


def create_diagnostic_subgraph(
    session_factory: async_sessionmaker[AsyncSession],
) -> StateGraph:
    """Construct diagnostic evaluation subgraph."""
    graph = StateGraph(LearningWorkflowState)

    async def detect_returning_node(state: LearningWorkflowState) -> dict:
        async with session_factory() as session:
            diag_service = DiagnosticService(session)
            profile = await diag_service.detect_returning_learner(
                user_id=state["user_id"],
                course_id=state["course_id"],
            )

        logs = list(state.get("logs", []))
        if profile.is_returning and profile.is_diagnostic_recommended:
            logs.append(f"Diagnostic Recommended: {profile.diagnostic_reason}")

        return {
            "logs": logs,
        }

    graph.add_node("detect_returning", detect_returning_node)
    graph.set_entry_point("detect_returning")
    graph.add_edge("detect_returning", END)

    return graph.compile()
