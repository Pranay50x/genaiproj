"""
models/persona_schemas.py

Phase 6 — Debater Persona Engineering

Pydantic schemas for agent persona configuration.

Each debater agent is governed by a ``PersonaConfig`` that defines:
  - Its system prompt template and identity description
  - Analysis priorities (ordered list of concerns)
  - Scoring rubric (weighted dimensions for evaluating architecture)
  - Penalty and reward patterns (architectural anti-patterns to flag)
  - RAG query augmentation hints

These schemas are consumed by the agent node functions (Phase 7)
to construct the final LLM prompt at runtime.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class PersonaType(StrEnum):
    """Canonical persona identifiers — one per debater agent."""

    COST_OPTIMIST = "cost_optimist"
    SECURITY_PARANOID = "security_paranoid"
    SCALABILITY_REALIST = "scalability_realist"


class AnalysisDimension(StrEnum):
    """Dimensions along which an agent scores an architecture."""

    COST_EFFICIENCY = "cost_efficiency"
    RESOURCE_UTILIZATION = "resource_utilization"
    OPERATIONAL_OVERHEAD = "operational_overhead"
    DATA_PROTECTION = "data_protection"
    ACCESS_CONTROL = "access_control"
    NETWORK_SECURITY = "network_security"
    COMPLIANCE = "compliance"
    THREAT_SURFACE = "threat_surface"
    HORIZONTAL_SCALABILITY = "horizontal_scalability"
    VERTICAL_SCALABILITY = "vertical_scalability"
    AVAILABILITY = "availability"
    THROUGHPUT = "throughput"
    LATENCY = "latency"
    CACHE_EFFICIENCY = "cache_efficiency"


# ---------------------------------------------------------------------------
# Persona Building Blocks
# ---------------------------------------------------------------------------


class ScoringWeight(BaseModel):
    """A single dimension weight in the agent's scoring rubric."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    dimension: AnalysisDimension = Field(
        ...,
        description="The analysis dimension being weighted.",
    )
    weight: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description=(
            "Relative importance weight (0–1). Weights across all dimensions should sum to 1.0."
        ),
    )
    rationale: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Why this dimension matters for this persona.",
    )


class PenaltyPattern(BaseModel):
    """An architectural anti-pattern that triggers a penalty in the agent's analysis."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pattern_name: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description=(
            "Short name for the anti-pattern (e.g., 'idle-compute', 'single-point-of-failure')."
        ),
    )
    description: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="What this pattern looks like in an architecture.",
    )
    severity: str = Field(
        ...,
        description="How severely this pattern should be flagged: 'warning' | 'critical'.",
    )


class RewardPattern(BaseModel):
    """An architectural best-practice that the agent should actively reward / praise."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    pattern_name: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description="Short name for the best-practice pattern.",
    )
    description: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="What this pattern looks like in an architecture.",
    )


class RAGQueryHint(BaseModel):
    """A hint for augmenting RAG retrieval queries with persona-specific context."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    topic: str = Field(
        ...,
        min_length=3,
        max_length=200,
        description="Topic area for RAG retrieval (e.g., 'cost optimization', 'zero-trust').",
    )
    query_template: str = Field(
        ...,
        min_length=10,
        max_length=500,
        description=(
            "Template for RAG query augmentation. May include "
            "'{component}' as a placeholder for the architecture component under analysis."
        ),
    )


# ---------------------------------------------------------------------------
# Top-Level Persona Config
# ---------------------------------------------------------------------------


class PersonaConfig(BaseModel):
    """
    Complete configuration for a debater agent persona.

    Consumed by the agent node function (Phase 7) to construct the
    system prompt and guide the agent's analytical behaviour.
    """

    model_config = ConfigDict(extra="forbid")

    persona_type: PersonaType = Field(
        ...,
        description="Which persona this config defines.",
    )
    display_name: str = Field(
        ...,
        min_length=3,
        max_length=100,
        description="Human-readable display name (e.g., 'Cost-Optimist Agent').",
    )
    tagline: str = Field(
        ...,
        min_length=5,
        max_length=300,
        description="One-line description of the agent's bias / role.",
    )
    system_prompt: str = Field(
        ...,
        min_length=50,
        description=(
            "The full system prompt injected into the LLM. "
            "Defines the persona's identity, analytical constraints, "
            "and output requirements."
        ),
    )
    analysis_priorities: list[str] = Field(
        ...,
        min_length=1,
        description=(
            "Ordered list of the agent's top priorities when evaluating "
            "an architecture (most important first)."
        ),
    )
    scoring_rubric: list[ScoringWeight] = Field(
        ...,
        min_length=1,
        description="Weighted scoring rubric across analysis dimensions.",
    )
    penalty_patterns: list[PenaltyPattern] = Field(
        default_factory=lambda: list[PenaltyPattern](),
        description="Anti-patterns the agent should flag as penalties.",
    )
    reward_patterns: list[RewardPattern] = Field(
        default_factory=lambda: list[RewardPattern](),
        description="Best-practice patterns the agent should reward.",
    )
    rag_query_hints: list[RAGQueryHint] = Field(
        default_factory=lambda: list[RAGQueryHint](),
        description="Hints for augmenting RAG queries with persona-specific context.",
    )
    critique_focus_areas: list[str] = Field(
        default_factory=lambda: list[str](),
        description=(
            "Specific areas this agent should focus on when critiquing "
            "other agents' proposals (e.g., 'hidden costs', 'attack vectors')."
        ),
    )
    concession_triggers: list[str] = Field(
        default_factory=lambda: list[str](),
        description=(
            "Conditions under which this agent should concede to an opponent's point "
            "(e.g., 'when data-at-rest encryption has negligible performance impact')."
        ),
    )
