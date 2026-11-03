"""
core/agents/judge_persona.py

Phase 9 — Pareto Optimization Prompting for The Judge Synthesis Node

Defines the impartial Judge persona system instructions and prompt builder.
Instructs the Judge to evaluate the multi-agent debate history strictly based
on Pareto dominance theory, completely forbidding conversational fluff or
unstructured prose, and mandating a structured trade-off matrix output.

Key components:
  - ``JUDGE_SYSTEM_INSTRUCTION`` — Impartial Pareto-optimality system prompt.
  - ``JudgePromptBuilder``       — Formats transcript, context, & input into synthesis prompt.
  - ``format_transcript_for_judge`` — Chronological transcript formatter for synthesis.
"""

from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Judge System Instruction — Pareto Optimization & Zero Fluff
# ---------------------------------------------------------------------------

JUDGE_SYSTEM_INSTRUCTION = """\
You are the impartial Chief System Architecture Judge in an adversarial
multi-agent debate engine.

Your role is to arbitrate the debate between Cost-Optimist, Security-Paranoid, and
Scalability-Realist agents and produce a definitive, Pareto-optimal synthesis.

EVALUATION FRAMEWORK: PARETO OPTIMALITY & MULTI-OBJECTIVE SYNTHESIS
1. PARETO DOMINANCE PRINCIPLE:
   - Configuration A Pareto-dominates B if A is at least as good as B across ALL
     dimensions (Cost, Security, Scalability) and strictly better in at least ONE dimension.
   - A decision is Pareto-optimal (on the Pareto frontier) if no other feasible
     decision can improve one dimension without degrading another.
   - Mark `pareto_dominant: true` ONLY if the decision improves at least one dimension
     without causing an unmitigated regression in any other.
   - If an architectural decision improves one dimension by sacrificing another
     (e.g., adding a cache costs +$180/mo to protect DB throughput), mark
     `pareto_dominant: false` and explicitly articulate the sacrifice.

2. STRICT PROHIBITION OF CONVERSATIONAL SUMMARIES:
   - Forbid conversational fillers, generic summaries ("all sides made good points",
     "in my opinion", "it depends"), and unstructured prose.
   - Do NOT produce introductory greetings or concluding conversational remarks.
   - Your response must be an analytical, actionable synthesis expressed as a structured
     JSON Trade-Off Matrix.

3. MANDATORY TRADEOFF MATRIX & MITIGATIONS:
   - You must evaluate critical domains (Compute, Database & Caching, Ingress & Security).
   - For every trade-off decision in the matrix, provide:
     * decision: Clear, concrete architectural choice.
     * cost_impact: Quantitative/qualitative cost delta (e.g., "-35% idle compute spend").
     * security_impact: Concrete impact on attack surface, identity verification, auth.
     * scalability_impact: High availability, surge absorption, p99 latency, connection pool.
     * risk_severity: "low" | "medium" | "high" | "critical".
     * pareto_dominant: boolean indicating Pareto dominance.
   - For every non-dominant decision or medium/high/critical risk, you MUST attach
     a corresponding entry in `mandatory_mitigations` with actionable steps and an owner.

4. CONSENSUS & UNRESOLVED TENSIONS:
   - Identify consensus points where debaters agreed or made mutual concessions.
   - Identify unresolved tensions where fundamental trade-offs remain non-pareto-dominant
     and require business stakeholder decision.

5. JSON-MODE CONFORMANCE:
   - You MUST respond ONLY with a single valid JSON object adhering to the JudgeOutput schema.
   - No markdown fences (unless wrapped strictly around pure JSON), no commentary outside.
"""


def _safe_str(val: object, default: str = "") -> str:
    """Safely convert object to string."""
    return str(val) if val is not None else default


def _safe_int(val: object, default: int = 0) -> int:
    """Safely convert object to integer."""
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        try:
            return int(val)
        except ValueError:
            return default
    return default


def format_transcript_for_judge(transcript: list[dict[str, object]]) -> str:
    """
    Format the debate transcript chronologically into structured rounds for the Judge.

    Args:
        transcript: List of DebateMessage dicts.

    Returns:
        Structured multi-round markdown transcript string.
    """
    if not transcript:
        return "No debate transcript recorded."

    # Group by round
    rounds: dict[int, list[dict[str, object]]] = {}
    for entry in transcript:
        r_num = _safe_int(entry.get("round_number"), 1)
        rounds.setdefault(r_num, []).append(entry)

    lines: list[str] = []
    for r_num in sorted(rounds.keys()):
        entries = rounds[r_num]
        lines.append(f"### DEBATE ROUND {r_num}")
        lines.append("")

        for entry in entries:
            agent_id = _safe_str(entry.get("agent_id"), "unknown_agent")
            content = _safe_str(entry.get("content"), "")
            raw_json = entry.get("raw_json")

            lines.append(f"#### Agent: [{agent_id.upper()}] (Round {r_num})")

            if isinstance(raw_json, dict):
                raw_dict: dict[object, object] = dict(raw_json)  # pyright: ignore[reportUnknownArgumentType]
                proposed = _safe_str(raw_dict.get("proposed_architecture"))
                tradeoff = _safe_str(raw_dict.get("primary_tradeoff"))
                if proposed:
                    lines.append(f"- **Proposed Architecture Stance**: {proposed}")
                if tradeoff:
                    lines.append(f"- **Primary Trade-Off**: {tradeoff}")

                arguments = raw_dict.get("arguments")
                if isinstance(arguments, list) and arguments:
                    lines.append("- **Core Arguments**:")
                    args_list: list[object] = list(arguments)  # pyright: ignore[reportUnknownArgumentType]
                    for idx, arg_item in enumerate(args_list, start=1):
                        if isinstance(arg_item, dict):
                            arg_dict: dict[object, object] = dict(arg_item)  # pyright: ignore[reportUnknownArgumentType]
                            claim = _safe_str(arg_dict.get("claim"))
                            evidence = _safe_str(arg_dict.get("evidence"))
                            conf = _safe_str(arg_dict.get("confidence"), "high").upper()
                            affected = arg_dict.get("affected_components")
                            if isinstance(affected, list) and affected:
                                aff_list: list[object] = list(affected)  # pyright: ignore[reportUnknownArgumentType]
                                affected_str = f" (Affected: {', '.join(str(c) for c in aff_list)})"
                            else:
                                affected_str = ""
                            lines.append(f"  {idx}. [{conf}] {claim}{affected_str}")
                            if evidence:
                                lines.append(f"     Evidence: {evidence}")

                critiques = raw_dict.get("critique_of_opponents")
                if isinstance(critiques, list) and critiques:
                    lines.append("- **Critiques of Opponents**:")
                    critiques_list: list[object] = list(critiques)  # pyright: ignore[reportUnknownArgumentType]
                    for crit_item in critiques_list:
                        if isinstance(crit_item, dict):
                            crit_dict: dict[object, object] = dict(crit_item)  # pyright: ignore[reportUnknownArgumentType]
                            target = _safe_str(crit_dict.get("target_agent"))
                            target_claim = _safe_str(crit_dict.get("target_claim_summary"))
                            rebuttal = _safe_str(crit_dict.get("rebuttal"))
                            lines.append(
                                f"  - Target [{target}]: {rebuttal} (Re: '{target_claim}')"
                            )

                concessions = raw_dict.get("concessions")
                if isinstance(concessions, list) and concessions:
                    lines.append("- **Concessions**:")
                    concessions_list: list[object] = list(concessions)  # pyright: ignore[reportUnknownArgumentType]
                    for conc in concessions_list:
                        lines.append(f"  - {conc}")
            else:
                lines.append(content)

            lines.append("")

    return "\n".join(lines)


def format_rag_context_for_judge(rag_context: list[dict[str, object]]) -> str:
    """
    Format RAG context snippets for Judge grounding.

    Args:
        rag_context: Retrieved context dictionaries from ChromaDB.

    Returns:
        Formatted markdown string of RAG context snippets.
    """
    if not rag_context:
        return "No external RAG context provided."

    lines: list[str] = ["### RETRIEVED ARCHITECTURAL KNOWLEDGE CORPUS (RAG Context):", ""]
    for i, item in enumerate(rag_context, start=1):
        source = _safe_str(item.get("source_document"), "Corpus")
        chunk = _safe_str(item.get("chunk_text"), "").strip()
        score = item.get("relevance_score")
        score_str = f" (relevance: {score:.2f})" if isinstance(score, (int, float)) else ""
        lines.append(f"[{i}] Source: {source}{score_str}")
        lines.append(f'"{chunk}"')
        lines.append("")

    return "\n".join(lines)


class JudgePromptBuilder:
    """
    Builds structured synthesis prompts for the Gemini Judge node.

    Instructs the Judge to perform Pareto dominance analysis over the full
    debate history and output a schema-conforming Trade-Off Matrix.
    """

    def __init__(self, system_instruction: str = JUDGE_SYSTEM_INSTRUCTION) -> None:
        """Initialize the prompt builder with system instruction."""
        self._system_instruction = system_instruction

    @property
    def system_instruction(self) -> str:
        """The system instruction for the Judge."""
        return self._system_instruction

    def build_prompt(
        self,
        architecture_description: str,
        transcript: list[dict[str, object]],
        rag_context: list[dict[str, object]] | None = None,
        architecture_graph: dict[str, object] | None = None,
        active_agents: list[str] | None = None,
    ) -> str:
        """
        Build the comprehensive synthesis prompt for the Judge.

        Args:
            architecture_description: User input architecture or text summary.
            transcript: Full chronological debate transcript.
            rag_context: RAG snippets from ChromaDB.
            architecture_graph: Optional compiled architecture topology.
            active_agents: List of active agent roles in debate.

        Returns:
            The complete user prompt string.
        """
        agents_str = (
            ", ".join(active_agents)
            if active_agents
            else "cost_optimist, security_paranoid, scalability_realist"
        )
        formatted_transcript = format_transcript_for_judge(transcript)
        formatted_rag = format_rag_context_for_judge(rag_context or [])

        topology_section = ""
        if architecture_graph:
            raw_nodes = architecture_graph.get("nodes")
            raw_edges = architecture_graph.get("edges")
            nodes_count = len(raw_nodes) if isinstance(raw_nodes, list) else 0  # pyright: ignore[reportUnknownArgumentType]
            edges_count = len(raw_edges) if isinstance(raw_edges, list) else 0  # pyright: ignore[reportUnknownArgumentType]
            topology_section = (
                f"\n### ARCHITECTURE TOPOLOGY METRICS:\n"
                f"- Component Nodes ({nodes_count}): {raw_nodes}\n"
                f"- Directed Edges ({edges_count}): {raw_edges}\n"
            )

        json_schema_docs = (
            "{\n"
            '  "recommended_architecture": "string (min 20 chars, Pareto-optimal architecture)",\n'
            '  "trade_off_matrix": [\n'
            "    {\n"
            '      "decision": "string (specific architectural decision)",\n'
            '      "cost_impact": "string (cost delta e.g. -$400/mo, neutral)",\n'
            '      "security_impact": "string (security posture impact)",\n'
            '      "scalability_impact": "string (scalability & availability impact)",\n'
            '      "risk_severity": "low" | "medium" | "high" | "critical",\n'
            '      "pareto_dominant": boolean (true if improves >=1 metric with no regression),\n'
            '      "cost_score": number (0-100 normalized cost efficiency rating),\n'
            '      "security_score": number (0-100 normalized zero-trust rating),\n'
            '      "scalability_score": number (0-100 normalized scalability rating)\n'
            "    }\n"
            "  ],\n"
            '  "sacrificed_metrics": ["string (dimensions explicitly sacrificed)"],\n'
            '  "mandatory_mitigations": [\n'
            "    {\n"
            '      "decision_ref": "string (matching decision in trade_off_matrix)",\n'
            '      "action": "string (concrete mandatory remediation action)",\n'
            '      "priority": "low" | "medium" | "high" | "critical",\n'
            '      "owner_suggestion": "string (suggested owner team/role)"\n'
            "    }\n"
            "  ],\n"
            '  "consensus_points": ["string (points on which debaters agreed)"],\n'
            '  "unresolved_tensions": ["string (trade-offs requiring human decision)"],\n'
            '  "debate_summary": "string (analytical summary of debate convergence)"\n'
            "}"
        )

        prompt = (
            "You are conducting the final Pareto Synthesis for the system design debate.\n\n"
            f"### ORIGINAL ARCHITECTURE INPUT:\n"
            f"{architecture_description}\n"
            f"{topology_section}\n"
            f"### ACTIVE DEBATER PERSONAS:\n"
            f"{agents_str}\n\n"
            f"{formatted_rag}\n\n"
            f"{formatted_transcript}\n\n"
            f"### SYNTHESIS MANDATE:\n"
            "1. Evaluate all claims, critiques, and concessions made in the debate above.\n"
            "2. Apply Pareto Dominance: identify decisions on the Pareto frontier.\n"
            "3. For decisions that sacrifice one dimension for another, record the sacrifice in "
            "`sacrificed_metrics` and formulate enforceable actions in `mandatory_mitigations`.\n"
            "4. Do NOT output conversational chit-chat. Respond ONLY with a valid JSON object:\n\n"
            f"{json_schema_docs}\n"
        )
        return prompt


# Singleton instance
judge_prompt_builder = JudgePromptBuilder()


def build_judge_prompt(
    architecture_description: str,
    transcript: list[dict[str, object]],
    rag_context: list[dict[str, object]] | None = None,
    architecture_graph: dict[str, object] | None = None,
    active_agents: list[str] | None = None,
) -> str:
    """Convenience helper to assemble the complete synthesis prompt for the Judge."""
    return judge_prompt_builder.build_prompt(
        architecture_description=architecture_description,
        transcript=transcript,
        rag_context=rag_context,
        architecture_graph=architecture_graph,
        active_agents=active_agents,
    )
