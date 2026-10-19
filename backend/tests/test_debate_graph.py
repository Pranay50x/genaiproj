"""
tests/test_debate_graph.py

Integration tests for Phase 7 LangGraph state machine construction and debate execution.
"""

from __future__ import annotations

import pytest

from core.agents.groq_client import GroqConfig, GroqDebaterClient
from core.graphs.debate_graph import (
    DebateGraphBuilder,
    create_debate_graph,
    create_initial_debate_state,
    run_debate_graph,
    run_debate_graph_async,
)
from models.graph_state import DebateMessage
from models.input_schemas import AnalysisScope

# ---------------------------------------------------------------------------
# Test create_initial_debate_state
# ---------------------------------------------------------------------------


def test_create_initial_debate_state_full_scope() -> None:
    """Test initial state creation with full analysis scope."""
    state = create_initial_debate_state(
        description="A web app with API Gateway and Postgres",
        input_format="text",
        analysis_scope=AnalysisScope.FULL.value,
        max_rounds=3,
    )
    assert state.get("input_description") == "A web app with API Gateway and Postgres"
    assert state.get("input_format") == "text"
    assert state.get("analysis_scope") == "full"
    assert state.get("current_round") == 1
    assert state.get("max_rounds") == 3
    assert state.get("is_complete") is False
    assert state.get("transcript") == []
    assert state.get("rag_context") == []
    active = state.get("active_agents") or []
    assert len(active) == 3
    assert "cost_optimist" in active
    assert "security_paranoid" in active
    assert "scalability_realist" in active


@pytest.mark.parametrize(
    ("scope", "expected_agents"),
    [
        (
            AnalysisScope.COST_VS_SECURITY.value,
            ["cost_optimist", "security_paranoid"],
        ),
        (
            AnalysisScope.COST_VS_SCALABILITY.value,
            ["cost_optimist", "scalability_realist"],
        ),
        (
            AnalysisScope.SECURITY_VS_SCALABILITY.value,
            ["security_paranoid", "scalability_realist"],
        ),
    ],
)
def test_create_initial_debate_state_scoped(scope: str, expected_agents: list[str]) -> None:
    """Test initial state correctly filters active agents for scoped debates."""
    state = create_initial_debate_state(
        description="graph TD\n  A --> B",
        input_format="mermaid",
        analysis_scope=scope,
    )
    assert state.get("active_agents") == expected_agents


# ---------------------------------------------------------------------------
# Test DebateGraphBuilder & create_debate_graph
# ---------------------------------------------------------------------------


def test_debate_graph_builder_parallel_compilation() -> None:
    """Test building and compiling parallel debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    builder = DebateGraphBuilder(llm_client=mock_client)
    builder.register_nodes()
    builder.wire_parallel_topology()
    graph = builder.compile()
    assert graph is not None


def test_debate_graph_builder_sequential_compilation() -> None:
    """Test building and compiling sequential debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    builder = DebateGraphBuilder(llm_client=mock_client)
    builder.register_nodes()
    builder.wire_sequential_topology()
    graph = builder.compile()
    assert graph is not None


def test_create_debate_graph_factory() -> None:
    """Test convenience factory create_debate_graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    graph = create_debate_graph(mode="parallel", llm_client=mock_client)
    assert graph is not None


# ---------------------------------------------------------------------------
# Test End-to-End Execution (Sync & Async)
# ---------------------------------------------------------------------------


def test_run_debate_graph_parallel_turn() -> None:
    """
    Test full parallel debate execution turn:
    1. RAG context injection populates rag_context in state.
    2. Parallel fan-out executes all 3 debater nodes.
    3. Transcript receives 3 validated DebateMessages.
    """
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description=(
            "graph TD\n"
            "  gw[API Gateway] --> auth[Auth Service]\n"
            "  gw --> orders[Order Service]\n"
            "  orders --> db[(PostgreSQL)]\n"
            "  orders --> cache[(Redis)]\n"
        ),
        input_format="mermaid",
    )

    final_state = run_debate_graph(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    # 1. Verify RAG context populated
    rag_context = final_state.get("rag_context", [])
    assert len(rag_context) >= 1
    assert "chunk_text" in rag_context[0]

    # 2. Verify transcript has 3 messages (one per debater)
    transcript = final_state.get("transcript", [])
    assert len(transcript) == 3

    agent_ids = [str(msg["agent_id"]) for msg in transcript]
    assert "cost_optimist" in agent_ids
    assert "security_paranoid" in agent_ids
    assert "scalability_realist" in agent_ids

    # 3. Validate every message satisfies DebateMessage schema
    for item in transcript:
        msg = DebateMessage.model_validate(item)
        assert msg.round_number == 1
        assert msg.is_valid is True
        assert msg.raw_json is not None


def test_run_debate_graph_sequential_turn() -> None:
    """Test sequential debate execution pipeline."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="E-commerce service with Aurora DB and SQS",
    )

    final_state = run_debate_graph(
        initial_state=initial_state,
        mode="sequential",
        llm_client=mock_client,
    )

    transcript = final_state.get("transcript", [])
    assert len(transcript) == 3

    # In sequential mode, execution order is fixed
    assert transcript[0]["agent_id"] == "cost_optimist"
    assert transcript[1]["agent_id"] == "security_paranoid"
    assert transcript[2]["agent_id"] == "scalability_realist"


@pytest.mark.asyncio
async def test_run_debate_graph_async_turn() -> None:
    """Test asynchronous execution of debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Serverless event processing with Lambda and DynamoDB",
    )

    final_state = await run_debate_graph_async(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    transcript = final_state.get("transcript", [])
    assert len(transcript) == 3
    assert len(final_state.get("rag_context", [])) >= 1
