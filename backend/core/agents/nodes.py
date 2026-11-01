"""
core/agents/nodes.py

Phase 7 — LangGraph Node Functions for Debater Agents

Implements the LangGraph node functions for each debater persona:
  - ``cost_optimist_node``        — Cost-Optimist agent node
  - ``security_paranoid_node``    — Security-Paranoid agent node
  - ``scalability_realist_node``  — Scalability-Realist agent node
  - ``create_debater_node``       — Factory for parameterized debater nodes
  - ``format_debater_output_to_content`` — Formats structured JSON to readable transcript
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from core.agents.base_persona import PromptBuilder, get_persona_config_by_role
from core.agents.groq_client import GroqDebaterClient
from core.agents.judge_node import (
    create_async_judge_node,
    create_judge_node,
    format_judge_output_to_content,
    judge_node,
    judge_node_async,
)
from models.agent_output import AgentRole, DebaterOutput
from models.graph_state import DebateMessage, DebateState

logger = logging.getLogger(__name__)


def format_debater_output_to_content(output: DebaterOutput) -> str:
    """
    Format structured DebaterOutput into a human-readable argument transcript.

    Used to populate ``DebateMessage.content`` while retaining the original
    structured dict in ``DebateMessage.raw_json``.

    Args:
        output: Validated DebaterOutput from agent.

    Returns:
        Formatted multi-line markdown string.
    """
    lines: list[str] = [
        f"**Proposed Architecture Stance** (Round {output.round_number}):",
        f"{output.proposed_architecture}",
        "",
        f"**Primary Trade-Off**: {output.primary_tradeoff}",
        "",
        "**Core Arguments**:",
    ]

    for i, arg in enumerate(output.arguments, start=1):
        components_str = (
            f" [Affected: {', '.join(arg.affected_components)}]" if arg.affected_components else ""
        )
        lines.append(
            f"  {i}. ({arg.confidence.value.upper()}) {arg.claim}{components_str}\n"
            f"     *Evidence*: {arg.evidence}"
        )

    if output.critique_of_opponents:
        lines.append("")
        lines.append("**Critique of Opponents**:")
        for critique in output.critique_of_opponents:
            lines.append(
                f"  - Against [{critique.target_agent}]: {critique.rebuttal} "
                f"(re: '{critique.target_claim_summary}')"
            )

    if output.concessions:
        lines.append("")
        lines.append("**Concessions**:")
        for concession in output.concessions:
            lines.append(f"  - {concession}")

    return "\n".join(lines)


def _extract_architecture_description(state: DebateState) -> str:
    """Extract or format the architecture description from state."""
    # 1. Prefer input_description if available
    input_desc = str(state.get("input_description", "")).strip()
    if input_desc:
        return input_desc

    # 2. Or format from architecture_graph
    arch_graph = state.get("architecture_graph")
    if arch_graph is not None:
        nodes = arch_graph.get("nodes")
        edges = arch_graph.get("edges")
        lines: list[str] = ["Architecture Topology:"]
        if isinstance(nodes, list):
            lines.append("Nodes:")
            nodes_list: list[object] = list(nodes)  # pyright: ignore[reportUnknownArgumentType]
            for item in nodes_list:
                if isinstance(item, dict):
                    node: dict[object, object] = dict(item)  # pyright: ignore[reportUnknownArgumentType]
                    lines.append(
                        f"  - {node.get('id')} ({node.get('label')}) type={node.get('node_type')}"
                    )
        if isinstance(edges, list):
            lines.append("Edges:")
            edges_list: list[object] = list(edges)  # pyright: ignore[reportUnknownArgumentType]
            for item in edges_list:
                if isinstance(item, dict):
                    edge: dict[object, object] = dict(item)  # pyright: ignore[reportUnknownArgumentType]
                    lines.append(
                        f"  - {edge.get('source')} -> {edge.get('target')} [{edge.get('label')}]"
                    )
        return "\n".join(lines)

    return "Generic 3-tier web application architecture"


def create_debater_node(
    agent_role: str | AgentRole,
    llm_client: GroqDebaterClient | None = None,
) -> Callable[[DebateState], dict[str, object]]:
    """
    Factory creating a synchronous LangGraph node function for a debater agent.

    Args:
        agent_role: The role/persona of the agent.
        llm_client: GroqDebaterClient instance (uses defaults if None).

    Returns:
        Callable LangGraph node function conforming to (DebateState) -> dict[str, object].
    """
    role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)
    client = llm_client or GroqDebaterClient()
    config = get_persona_config_by_role(role_str)
    builder = PromptBuilder(config)

    def debater_node(state: DebateState) -> dict[str, object]:
        round_number = int(state.get("current_round") or 1)
        max_rounds = int(state.get("max_rounds") or 3)
        arch_description = _extract_architecture_description(state)
        rag_context = state.get("rag_context") or []
        debate_history = state.get("transcript") or []

        prompt = builder.build(
            architecture_description=arch_description,
            rag_context=rag_context,
            debate_history=debate_history,
            round_number=round_number,
            max_rounds=max_rounds,
        )

        output: DebaterOutput = client.generate_response_sync(
            prompt=prompt,
            agent_role=role_str,
            round_number=round_number,
        )

        content = format_debater_output_to_content(output)
        raw_json_dict: dict[str, object] = dict(output.model_dump())

        message = DebateMessage(
            agent_id=role_str,
            round_number=round_number,
            content=content,
            raw_json=raw_json_dict,
            is_valid=True,
            retry_count=0,
        )

        message_dict: dict[str, object] = dict(message.model_dump())
        return {"transcript": [message_dict]}

    return debater_node


def create_async_debater_node(
    agent_role: str | AgentRole,
    llm_client: GroqDebaterClient | None = None,
) -> Callable[[DebateState], Any]:
    """
    Factory creating an asynchronous LangGraph node function for a debater agent.

    Args:
        agent_role: The role/persona of the agent.
        llm_client: GroqDebaterClient instance.

    Returns:
        Async callable LangGraph node function.
    """
    role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)
    client = llm_client or GroqDebaterClient()
    config = get_persona_config_by_role(role_str)
    builder = PromptBuilder(config)

    async def async_debater_node(state: DebateState) -> dict[str, object]:
        round_number = int(state.get("current_round") or 1)
        max_rounds = int(state.get("max_rounds") or 3)
        arch_description = _extract_architecture_description(state)
        rag_context = state.get("rag_context") or []
        debate_history = state.get("transcript") or []

        prompt = builder.build(
            architecture_description=arch_description,
            rag_context=rag_context,
            debate_history=debate_history,
            round_number=round_number,
            max_rounds=max_rounds,
        )

        output: DebaterOutput = await client.generate_response(
            prompt=prompt,
            agent_role=role_str,
            round_number=round_number,
        )

        content = format_debater_output_to_content(output)
        raw_json_dict: dict[str, object] = dict(output.model_dump())

        message = DebateMessage(
            agent_id=role_str,
            round_number=round_number,
            content=content,
            raw_json=raw_json_dict,
            is_valid=True,
            retry_count=0,
        )

        message_dict: dict[str, object] = dict(message.model_dump())
        return {"transcript": [message_dict]}

    return async_debater_node


# ---------------------------------------------------------------------------
# Specific Persona Node Functions (Sync)
# ---------------------------------------------------------------------------


def cost_optimist_node(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Cost-Optimist debater node function (synchronous)."""
    node_fn = create_debater_node(AgentRole.COST_OPTIMIST, client)
    return node_fn(state)


def security_paranoid_node(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Security-Paranoid debater node function (synchronous)."""
    node_fn = create_debater_node(AgentRole.SECURITY_PARANOID, client)
    return node_fn(state)


def scalability_realist_node(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Scalability-Realist debater node function (synchronous)."""
    node_fn = create_debater_node(AgentRole.SCALABILITY_REALIST, client)
    return node_fn(state)


# ---------------------------------------------------------------------------
# Specific Persona Node Functions (Async)
# ---------------------------------------------------------------------------


async def cost_optimist_node_async(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Cost-Optimist debater node function (asynchronous)."""
    node_fn = create_async_debater_node(AgentRole.COST_OPTIMIST, client)
    return await node_fn(state)


async def security_paranoid_node_async(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Security-Paranoid debater node function (asynchronous)."""
    node_fn = create_async_debater_node(AgentRole.SECURITY_PARANOID, client)
    return await node_fn(state)


async def scalability_realist_node_async(
    state: DebateState,
    client: GroqDebaterClient | None = None,
) -> dict[str, object]:
    """Scalability-Realist debater node function (asynchronous)."""
    node_fn = create_async_debater_node(AgentRole.SCALABILITY_REALIST, client)
    return await node_fn(state)


# ---------------------------------------------------------------------------
# Phase 9: Judge Synthesis Node Functions (__all__ exports)
# ---------------------------------------------------------------------------

__all__ = [
    "cost_optimist_node",
    "cost_optimist_node_async",
    "create_async_debater_node",
    "create_async_judge_node",
    "create_debater_node",
    "create_judge_node",
    "format_debater_output_to_content",
    "format_judge_output_to_content",
    "judge_node",
    "judge_node_async",
    "scalability_realist_node",
    "scalability_realist_node_async",
    "security_paranoid_node",
    "security_paranoid_node_async",
]
