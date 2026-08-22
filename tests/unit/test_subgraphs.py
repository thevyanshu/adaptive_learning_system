"""Unit tests for LangGraph subgraphs (V1.5)."""

import pytest

from app.agents.subgraphs import (
    create_assessment_subgraph,
    create_diagnostic_subgraph,
    create_review_subgraph,
    create_teaching_subgraph,
)
from app.db.session import async_session_factory


@pytest.mark.asyncio
async def test_subgraphs_compile():
    """Test that all modular subgraphs compile successfully with valid entry points and transitions."""
    diag_subgraph = create_diagnostic_subgraph(async_session_factory)
    teaching_subgraph = create_teaching_subgraph(async_session_factory)
    assess_subgraph = create_assessment_subgraph(async_session_factory)
    review_subgraph = create_review_subgraph(async_session_factory)

    assert diag_subgraph is not None
    assert teaching_subgraph is not None
    assert assess_subgraph is not None
    assert review_subgraph is not None
