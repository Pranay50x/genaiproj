"""
tests/test_debater_nodes.py

Unit tests for Phase 7 LangGraph debater node functions and transcript formatting.
"""

from __future__ import annotations

from typing import cast

import pytest

from core.agents.groq_client import GroqConfig, GroqDebaterClient, generate_mock_debater_output
from core.agents.nodes import (
    cost_optimist_node,
    cost_optimist_node_async,
    create_async_debater_node,
    create_debater_node,
    format_debater_output_to_content,
    scalability_realist_node,
    scalability_realist_node_async,
    security_paranoid_node,
    security_paranoid_node_async,
)
from models.agent_output import AgentRole, DebaterOutput
from models.graph_state import DebateMessage, DebateState

# ---------------------------------------------------------------------------
# Test format_debater_output_to_content
# ---------------------------------------------------------------------------


def test_format_debater_output_round_1() -> None:
    """Test transcript markdown formatting for round 1 output."""
    output = generate_mock_debater_output(AgentRole.COST_OPTIMIST, round_number=1)
    content = format_debater_output_to_content(output)

    assert "**Proposed Architecture Stance** (Round 1):" in content
    assert output.proposed_architecture in content
    assert f"**Primary Trade-Off**: {output.primary_tradeoff}" in content
    assert "**Core Arguments**:" in content
    assert output.arguments[0].claim in content


def test_format_debater_output_round_2_with_critiques() -> None:
    """Test transcript markdown formatting with critiques and concessions."""
    output = generate_mock_debater_output(AgentRole.SECURITY_PARANOID, round_number=2)
    content = format_debater_output_to_content(output)

    assert "**Critique of Opponents**:" in content
    assert output.critique_of_opponents[0].rebuttal in content
    assert "**Concessions**:" in content
    assert output.concessions[0] in content


# ---------------------------------------------------------------------------
# Test Debater Node Functions (Sync)
# ---------------------------------------------------------------------------


def test_cost_optimist_node_sync() -> None:
    """Test synchronous cost_optimist_node execution and state update."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    state: DebateState = {
        "input_description": "API Gateway talking to PostgreSQL database",
        "current_round": 1,
        "max_rounds": 3,
        "rag_context": [],
        "transcript": [],
    }

    result = cost_optimist_node(state, client=mock_client)
    assert "transcript" in result
    transcript = cast(list[dict[str, object]], result["transcript"])
    assert len(transcript) == 1

    msg_dict = transcript[0]
    msg = DebateMessage.model_validate(msg_dict)
    assert msg.agent_id == "cost_optimist"
    assert msg.round_number == 1
    assert msg.is_valid is True
    assert msg.raw_json is not None
    assert msg.raw_json["agent_id"] == "cost_optimist"


def test_security_paranoid_node_sync() -> None:
    """Test synchronous security_paranoid_node execution."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    state: DebateState = {
        "input_description": "Microservice with Redis cache and RabbitMQ",
        "current_round": 1,
        "max_rounds": 3,
        "rag_context": [],
        "transcript": [],
    }

    result = security_paranoid_node(state, client=mock_client)
    transcript = cast(list[dict[str, object]], result["transcript"])
    msg = DebateMessage.model_validate(transcript[0])
    assert msg.agent_id == "security_paranoid"


def test_scalability_realist_node_sync() -> None:
    """Test synchronous scalability_realist_node execution."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    state: DebateState = {
        "input_description": "High traffic e-commerce checkout flow",
        "current_round": 1,
        "max_rounds": 3,
        "rag_context": [],
        "transcript": [],
    }

    result = scalability_realist_node(state, client=mock_client)
    transcript = cast(list[dict[str, object]], result["transcript"])
    msg = DebateMessage.model_validate(transcript[0])
    assert msg.agent_id == "scalability_realist"


# ---------------------------------------------------------------------------
# Test Debater Node Functions (Async)
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_async_debater_nodes() -> None:
    """Test asynchronous execution of all three debater nodes."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    state: DebateState = {
        "input_description": "graph TD\n  A[Frontend] --> B[API Gateway] --> C[(Database)]",
        "current_round": 1,
        "max_rounds": 3,
        "rag_context": [],
        "transcript": [],
    }

    res_cost = await cost_optimist_node_async(state, client=mock_client)
    res_sec = await security_paranoid_node_async(state, client=mock_client)
    res_scale = await scalability_realist_node_async(state, client=mock_client)

    assert res_cost["transcript"][0]["agent_id"] == "cost_optimist"  # pyright: ignore[reportIndexIssue]
    assert res_sec["transcript"][0]["agent_id"] == "security_paranoid"  # pyright: ignore[reportIndexIssue]
    assert res_scale["transcript"][0]["agent_id"] == "scalability_realist"  # pyright: ignore[reportIndexIssue]


# ---------------------------------------------------------------------------
# Test Node Factories
# ---------------------------------------------------------------------------


def test_create_debater_node_custom_role() -> None:
    """Test node factory creates functional node function."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    node_fn = create_debater_node(AgentRole.COST_OPTIMIST, llm_client=mock_client)

    state: DebateState = {
        "input_description": "Three tier web service",
        "current_round": 2,
        "transcript": [
            DebateMessage(
                agent_id="security_paranoid",
                round_number=1,
                content="Mandate mutual TLS everywhere.",
                raw_json=generate_mock_debater_output(
                    AgentRole.SECURITY_PARANOID, round_number=1
                ).model_dump(),
            ).model_dump()
        ],
    }

    res = node_fn(state)
    msg = DebateMessage.model_validate(res["transcript"][0])  # pyright: ignore[reportIndexIssue]
    assert msg.round_number == 2
    raw = DebaterOutput.model_validate(msg.raw_json)
    assert len(raw.critique_of_opponents) > 0


@pytest.mark.asyncio
async def test_create_async_debater_node_custom_role() -> None:
    """Test async node factory creates functional async node function."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    async_node_fn = create_async_debater_node(
        AgentRole.SCALABILITY_REALIST,
        llm_client=mock_client,
    )

    state: DebateState = {
        "input_description": "Distributed messaging system with Kafka and Flink",
        "current_round": 1,
    }

    res = await async_node_fn(state)
    transcript = cast(list[dict[str, object]], res["transcript"])
    msg = DebateMessage.model_validate(transcript[0])
    assert msg.agent_id == "scalability_realist"
