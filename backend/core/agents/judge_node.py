"""
core/agents/judge_node.py

Phase 9 — LangGraph Node Functions for The Judge Synthesis Node

Implements the LangGraph node functions for the Judge agent:
  - ``format_judge_output_to_content`` — Formats structured JudgeOutput into markdown transcript
  - ``judge_node``                    — Synchronous Judge LangGraph node
  - ``judge_node_async``              — Asynchronous Judge LangGraph node
  - ``create_judge_node``             — Factory for synchronous Judge node
  - ``create_async_judge_node``       — Factory for asynchronous Judge node
"""

from __future__ import annotations

import logging
from collections.abc import Callable
from typing import Any

from core.agents.gemini_client import GeminiJudgeClient
from core.agents.judge_persona import build_judge_prompt
from models.agent_output import AgentRole, JudgeOutput
from models.graph_state import DebateMessage, DebateState

logger = logging.getLogger(__name__)


def format_judge_output_to_content(output: JudgeOutput) -> str:
    """
    Format a JudgeOutput instance into a rich markdown synthesis transcript.

    Used to populate ``DebateMessage.content`` while retaining the full
    raw JSON trade-off matrix in ``DebateMessage.raw_json``.

    Args:
        output: Validated JudgeOutput instance.

    Returns:
        Formatted multi-line markdown string.
    """
    lines: list[str] = [
        "## FINAL PARETO-OPTIMAL ARCHITECTURE SYNTHESIS",
        "",
        "### Recommended Architecture:",
        output.recommended_architecture,
        "",
        "### Trade-Off Matrix (Pareto Analysis):",
        "| Decision | Cost | Security | Scalability | Severity | Dominant? |",
        "|---|---|---|---|---|---|",
    ]

    for row in output.trade_off_matrix:
        dominant_str = "✅ YES" if row.pareto_dominant else "❌ NO (Sacrifice)"
        severity_str = row.risk_severity.value.upper()
        # Escape pipe symbols in strings if present
        dec = row.decision.replace("|", "/")
        cost = row.cost_impact.replace("|", "/")
        sec = row.security_impact.replace("|", "/")
        scal = row.scalability_impact.replace("|", "/")
        lines.append(f"| {dec} | {cost} | {sec} | {scal} | {severity_str} | {dominant_str} |")

    if output.sacrificed_metrics:
        lines.append("")
        lines.append("### Sacrificed Dimensions (Concessions for Optimal Balance):")
        for metric in output.sacrificed_metrics:
            lines.append(f"- {metric}")

    if output.mandatory_mitigations:
        lines.append("")
        lines.append("### Mandatory Remediation Actions (Mitigations):")
        for i, mit in enumerate(output.mandatory_mitigations, start=1):
            owner_info = f" [Owner: {mit.owner_suggestion}]" if mit.owner_suggestion else ""
            lines.append(
                f"{i}. [{mit.priority.value.upper()}]{owner_info} {mit.action}\n"
                f"   *(Addressed Decision: '{mit.decision_ref}')*"
            )

    if output.consensus_points:
        lines.append("")
        lines.append("### Consensus Points (Unanimously Agreed):")
        for cp in output.consensus_points:
            lines.append(f"- {cp}")

    if output.unresolved_tensions:
        lines.append("")
        lines.append("### Unresolved Tensions (Flagged for Stakeholder Review):")
        for ut in output.unresolved_tensions:
            lines.append(f"- ⚠️ {ut}")

    if output.debate_summary:
        lines.append("")
        lines.append("### Debate Convergence Summary:")
        lines.append(output.debate_summary)

    return "\n".join(lines)


def create_judge_node(
    client: GeminiJudgeClient | None = None,
) -> Callable[[DebateState], dict[str, object]]:
    """
    Factory creating a synchronous LangGraph node function for the Judge.

    Args:
        client: Optional GeminiJudgeClient instance.

    Returns:
        Callable LangGraph node function conforming to (DebateState) -> dict[str, object].
    """
    judge_client = client or GeminiJudgeClient()

    def judge_sync_node(state: DebateState) -> dict[str, object]:
        # If debate already failed fatally or has final matrix, return existing state
        if state.get("error") and not state.get("transcript"):
            logger.warning("Judge node bypassed due to fatal state error.")
            return {"is_complete": True}

        arch_desc = str(state.get("input_description", "")).strip() or "System Architecture"
        transcript: list[dict[str, object]] = list(state.get("transcript") or [])
        rag_context: list[dict[str, object]] = list(state.get("rag_context") or [])
        arch_graph = state.get("architecture_graph")
        active_agents = state.get("active_agents") or []
        current_round = int(state.get("current_round") or 1)

        prompt = build_judge_prompt(
            architecture_description=arch_desc,
            transcript=transcript,
            rag_context=rag_context,
            architecture_graph=arch_graph,
            active_agents=active_agents,
        )

        output: JudgeOutput = judge_client.synthesize_sync(
            prompt=prompt,
            architecture_description=arch_desc,
            transcript=transcript,
            architecture_graph=arch_graph,
        )

        content = format_judge_output_to_content(output)
        final_matrix_dict: dict[str, object] = dict(output.model_dump())

        judge_message = DebateMessage(
            agent_id=AgentRole.JUDGE.value,
            round_number=current_round,
            content=content,
            raw_json=final_matrix_dict,
            is_valid=True,
            retry_count=0,
        )

        logger.info(
            "Judge synthesis completed successfully with %d trade-off matrix entries.",
            len(output.trade_off_matrix),
        )

        return {
            "final_matrix": final_matrix_dict,
            "is_complete": True,
            "transcript": [dict(judge_message.model_dump())],
        }

    return judge_sync_node


def create_async_judge_node(
    client: GeminiJudgeClient | None = None,
) -> Callable[[DebateState], Any]:
    """
    Factory creating an asynchronous LangGraph node function for the Judge.

    Args:
        client: Optional GeminiJudgeClient instance.

    Returns:
        Async callable LangGraph node function for the Judge.
    """
    judge_client = client or GeminiJudgeClient()

    async def judge_async_node(state: DebateState) -> dict[str, object]:
        if state.get("error") and not state.get("transcript"):
            logger.warning("Judge node bypassed due to fatal state error.")
            return {"is_complete": True}

        arch_desc = str(state.get("input_description", "")).strip() or "System Architecture"
        transcript: list[dict[str, object]] = list(state.get("transcript") or [])
        rag_context: list[dict[str, object]] = list(state.get("rag_context") or [])
        arch_graph = state.get("architecture_graph")
        active_agents = state.get("active_agents") or []
        current_round = int(state.get("current_round") or 1)

        prompt = build_judge_prompt(
            architecture_description=arch_desc,
            transcript=transcript,
            rag_context=rag_context,
            architecture_graph=arch_graph,
            active_agents=active_agents,
        )

        output: JudgeOutput = await judge_client.synthesize(
            prompt=prompt,
            architecture_description=arch_desc,
            transcript=transcript,
            architecture_graph=arch_graph,
        )

        content = format_judge_output_to_content(output)
        final_matrix_dict: dict[str, object] = dict(output.model_dump())

        judge_message = DebateMessage(
            agent_id=AgentRole.JUDGE.value,
            round_number=current_round,
            content=content,
            raw_json=final_matrix_dict,
            is_valid=True,
            retry_count=0,
        )

        logger.info(
            "Judge async synthesis completed successfully with %d trade-off matrix entries.",
            len(output.trade_off_matrix),
        )

        return {
            "final_matrix": final_matrix_dict,
            "is_complete": True,
            "transcript": [dict(judge_message.model_dump())],
        }

    return judge_async_node


# ---------------------------------------------------------------------------
# Direct Node Functions
# ---------------------------------------------------------------------------


def judge_node(
    state: DebateState,
    client: GeminiJudgeClient | None = None,
) -> dict[str, object]:
    """Judge synthesis node function (synchronous)."""
    node_fn = create_judge_node(client)
    return node_fn(state)


async def judge_node_async(
    state: DebateState,
    client: GeminiJudgeClient | None = None,
) -> dict[str, object]:
    """Judge synthesis node function (asynchronous)."""
    node_fn = create_async_judge_node(client)
    result: dict[str, object] = await node_fn(state)
    return result
