"""
core/agents/base_persona.py

Phase 6 — Debater Persona Engineering

Base utilities for agent persona management and runtime prompt construction.

Responsibilities:
  - ``PromptBuilder`` — assembles the final prompt from persona config + runtime
    context (architecture graph, RAG snippets, debate transcript, round number).
  - ``get_all_persona_configs()`` — returns all three debater configs.
  - ``get_persona_config_by_role()`` — lookup a specific persona by AgentRole.
  - ``build_agent_prompt()`` — convenience wrapper that takes raw context data
    and returns a ready-to-send prompt string.

This module contains NO business logic — it is pure prompt assembly.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence

from models.agent_output import AgentRole
from models.persona_schemas import PersonaConfig, PersonaType

# ---------------------------------------------------------------------------
# Persona Registry
# ---------------------------------------------------------------------------

_ROLE_TO_PERSONA_TYPE: dict[str, PersonaType] = {
    AgentRole.COST_OPTIMIST: PersonaType.COST_OPTIMIST,
    AgentRole.SECURITY_PARANOID: PersonaType.SECURITY_PARANOID,
    AgentRole.SCALABILITY_REALIST: PersonaType.SCALABILITY_REALIST,
}


def get_all_persona_configs() -> list[PersonaConfig]:
    """
    Return all three debater persona configurations.

    Returns:
        A list of ``PersonaConfig`` instances for all debater agents.
    """
    from .cost_optimist import get_cost_optimist_config
    from .scalability_realist import get_scalability_realist_config
    from .security_paranoid import get_security_paranoid_config

    return [
        get_cost_optimist_config(),
        get_security_paranoid_config(),
        get_scalability_realist_config(),
    ]


def get_persona_config_by_role(role: str) -> PersonaConfig:
    """
    Look up a persona config by agent role string.

    Args:
        role: One of the ``AgentRole`` values (e.g., ``"cost_optimist"``).

    Returns:
        The matching ``PersonaConfig``.

    Raises:
        ValueError: If the role doesn't match any known persona.
    """
    persona_type = _ROLE_TO_PERSONA_TYPE.get(role)
    if persona_type is None:
        valid_roles = sorted(_ROLE_TO_PERSONA_TYPE.keys())
        msg = f"Unknown agent role '{role}'. Valid roles: {valid_roles}"
        raise ValueError(msg)

    for config in get_all_persona_configs():
        if config.persona_type == persona_type:
            return config

    msg = f"No persona config found for role '{role}'"
    raise ValueError(msg)


# ---------------------------------------------------------------------------
# Prompt Builder
# ---------------------------------------------------------------------------


class PromptBuilder:
    """
    Assembles the final LLM prompt from a persona config and runtime context.

    The builder produces a multi-section prompt with clear delimiters so the
    LLM can distinguish between identity instructions, context data, and
    task requirements.

    Usage::

        builder = PromptBuilder(persona_config)
        prompt = builder.build(
            architecture_description="graph TD ...",
            rag_context=[{"chunk_text": "...", "source": "..."}],
            debate_history=[{"agent_id": "security_paranoid", ...}],
            round_number=2,
        )
    """

    # Section delimiters for structured prompts
    _SECTION_SEP = "\n" + "=" * 72 + "\n"
    _SUBSECTION_SEP = "\n" + "-" * 48 + "\n"

    def __init__(self, persona_config: PersonaConfig) -> None:
        """
        Initialize the prompt builder with a persona config.

        Args:
            persona_config: The agent's persona configuration.
        """
        self._config = persona_config

    @property
    def config(self) -> PersonaConfig:
        """Return the underlying persona configuration."""
        return self._config

    def build(
        self,
        architecture_description: str,
        rag_context: Sequence[Mapping[str, object]] | None = None,
        debate_history: Sequence[Mapping[str, object]] | None = None,
        round_number: int = 1,
        max_rounds: int = 3,
    ) -> str:
        """
        Build the complete prompt string for one debate round.

        Args:
            architecture_description: The system architecture being analyzed
                (text description or parsed Mermaid graph).
            rag_context: List of RAG context snippets (serialized
                ``RetrievedContext`` dicts). ``None`` if no context available.
            debate_history: List of prior debate messages (serialized
                ``DebateMessage`` dicts). ``None`` or empty for round 1.
            round_number: Current debate round (1-indexed).
            max_rounds: Maximum number of rounds in this debate.

        Returns:
            The assembled prompt string ready to send to the LLM.
        """
        sections: list[str] = []

        # 1. System prompt (persona identity + constraints)
        sections.append(self._build_system_section())

        # 2. Architecture context
        sections.append(self._build_architecture_section(architecture_description))

        # 3. RAG context (if available)
        if rag_context:
            sections.append(self._build_rag_section(rag_context))

        # 4. Debate history (rounds 2+)
        if debate_history:
            sections.append(self._build_debate_history_section(debate_history))

        # 5. Task instructions for this round
        sections.append(
            self._build_task_section(
                round_number=round_number,
                max_rounds=max_rounds,
                has_history=bool(debate_history),
            )
        )

        return self._SECTION_SEP.join(sections)

    def _build_system_section(self) -> str:
        """Build the system identity section."""
        lines: list[str] = [
            f"# IDENTITY: {self._config.display_name}",
            f"Tagline: {self._config.tagline}",
            "",
            self._config.system_prompt,
        ]

        if self._config.analysis_priorities:
            lines.append("")
            lines.append("## YOUR ANALYSIS PRIORITIES (ordered by importance):")
            for i, priority in enumerate(self._config.analysis_priorities, start=1):
                lines.append(f"  {i}. {priority}")

        if self._config.critique_focus_areas:
            lines.append("")
            lines.append("## WHEN CRITIQUING OPPONENTS, FOCUS ON:")
            for area in self._config.critique_focus_areas:
                lines.append(f"  - {area}")

        if self._config.concession_triggers:
            lines.append("")
            lines.append("## CONCEDE AN OPPONENT'S POINT WHEN:")
            for trigger in self._config.concession_triggers:
                lines.append(f"  - {trigger}")

        return "\n".join(lines)

    def _build_architecture_section(self, description: str) -> str:
        """Build the architecture context section."""
        lines: list[str] = [
            "# ARCHITECTURE UNDER ANALYSIS",
            "",
            description,
        ]
        return "\n".join(lines)

    def _build_rag_section(self, rag_context: Sequence[Mapping[str, object]]) -> str:
        """Build the RAG context section."""
        lines: list[str] = [
            "# REFERENCE DOCUMENTATION (from knowledge base)",
            "",
            "Use the following engineering documentation to ground your arguments.",
            "Always cite specific patterns, benchmarks, or best practices from these snippets.",
            "",
        ]
        for i, snippet in enumerate(rag_context, start=1):
            source = snippet.get("source_document", "Unknown source")
            text = snippet.get("chunk_text", "")
            score = snippet.get("relevance_score", 0.0)
            lines.append(f"--- Snippet {i} (source: {source}, relevance: {score}) ---")
            lines.append(str(text))
            lines.append("")

        return "\n".join(lines)

    def _build_debate_history_section(
        self,
        debate_history: Sequence[Mapping[str, object]],
    ) -> str:
        """Build the debate history section for rounds 2+."""
        lines: list[str] = [
            "# DEBATE HISTORY (prior rounds)",
            "",
            "Review the following arguments from previous rounds.",
            "You MUST directly address other agents' claims in your critique_of_opponents.",
            "",
        ]
        for msg in debate_history:
            agent_id = msg.get("agent_id", "unknown")
            round_num = msg.get("round_number", "?")
            content = msg.get("content", "")
            lines.append(f"--- [{agent_id}] Round {round_num} ---")
            lines.append(str(content))
            lines.append("")

        return "\n".join(lines)

    def _build_task_section(
        self,
        round_number: int,
        max_rounds: int,
        has_history: bool,
    ) -> str:
        """Build the task instruction section."""
        lines: list[str] = [
            f"# TASK — Round {round_number} of {max_rounds}",
            "",
            "Analyze the architecture above from YOUR persona's perspective.",
            "You MUST respond with a valid JSON object conforming to the DebaterOutput schema:",
            "",
            "```json",
            "{",
            f'  "agent_id": "{self._config.persona_type.value}",',
            f'  "round_number": {round_number},',
            '  "proposed_architecture": "<your architectural stance>",',
            '  "primary_tradeoff": "<the single most important trade-off>",',
            '  "arguments": [',
            "    {",
            '      "claim": "<your core claim>",',
            '      "evidence": "<supporting evidence from RAG context or benchmarks>",',
            '      "confidence": "low" | "medium" | "high",',
            '      "affected_components": ["<node_id_1>", "<node_id_2>"]',
            "    }",
            "  ],",
        ]

        if has_history:
            lines.extend(
                [
                    '  "critique_of_opponents": [',
                    "    {",
                    '      "target_agent": "<agent being critiqued>",',
                    '      "target_claim_summary": "<brief summary of their claim>",',
                    '      "rebuttal": "<your counter-argument>"',
                    "    }",
                    "  ],",
                    '  "concessions": ["<points you concede are valid>"]',
                ]
            )
        else:
            lines.extend(
                [
                    '  "critique_of_opponents": [],',
                    '  "concessions": []',
                ]
            )

        lines.extend(
            [
                "}",
                "```",
                "",
                "RULES:",
                "  1. Output ONLY the JSON object — no prose, no markdown fences.",
                "  2. Every claim MUST have supporting evidence.",
                "  3. Affected_components MUST reference actual node IDs from the architecture.",
                f"  4. You have {max_rounds - round_number} rounds remaining after this one.",
            ]
        )

        if has_history:
            lines.append(
                f"  5. EVOLVE YOUR ARGUMENTS: In Round {round_number}, you MUST NOT repeat your "
                "prior claims or stance verbatim. Advance your architectural position, introduce "
                "new evidence, address counter-arguments raised by opponents, and refine "
                "trade-offs. Circular arguments that repeat previous rounds will be rejected "
                "by the validation engine."
            )
            lines.append(
                "  6. You MUST critique at least one opponent's argument from the prior round."
            )
            lines.append(
                "  7. Concede points where the opponent's argument is objectively stronger."
            )
        else:
            lines.append(
                "  5. This is Round 1 — no debate history exists yet. "
                "Focus on establishing your core position."
            )

        return "\n".join(lines)


# ---------------------------------------------------------------------------
# Convenience Function
# ---------------------------------------------------------------------------


def build_agent_prompt(
    agent_role: str,
    architecture_description: str,
    rag_context: Sequence[Mapping[str, object]] | None = None,
    debate_history: Sequence[Mapping[str, object]] | None = None,
    round_number: int = 1,
    max_rounds: int = 3,
) -> str:
    """
    Convenience function to build a complete agent prompt.

    Looks up the persona config by role, creates a PromptBuilder,
    and returns the assembled prompt string.

    Args:
        agent_role: Agent role string (e.g., ``"cost_optimist"``).
        architecture_description: The architecture being analyzed.
        rag_context: RAG context snippets (optional).
        debate_history: Prior debate messages (optional).
        round_number: Current round (1-indexed).
        max_rounds: Total rounds in this debate.

    Returns:
        The fully assembled prompt string.
    """
    config = get_persona_config_by_role(agent_role)
    builder = PromptBuilder(config)
    return builder.build(
        architecture_description=architecture_description,
        rag_context=rag_context,
        debate_history=debate_history,
        round_number=round_number,
        max_rounds=max_rounds,
    )
