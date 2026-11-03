"""
models/agent_output.py

Strict JSON output schemas for each debater agent and the Judge.

Every agent MUST return output conforming to these Pydantic models.
The validation node (Phase 8) uses these schemas to gate agent outputs
before they enter the debate transcript.

Agent output hierarchy:
  - ``AgentArgument``     — a single argument or critique point
  - ``DebaterOutput``     — full output of one debater agent per round
  - ``TradeOffEntry``     — one row of the Judge's trade-off matrix
  - ``Mitigation``        — a mandatory remediation action
  - ``JudgeOutput``       — the Judge's Pareto-optimal synthesis
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class AgentRole(StrEnum):
    """Canonical identifiers for agent personas."""

    COST_OPTIMIST = "cost_optimist"
    SECURITY_PARANOID = "security_paranoid"
    SCALABILITY_REALIST = "scalability_realist"
    JUDGE = "judge"


class Severity(StrEnum):
    """Risk severity levels used in trade-off entries."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"


class Confidence(StrEnum):
    """Confidence levels for agent arguments."""

    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"


# ---------------------------------------------------------------------------
# Debater Output Schemas
# ---------------------------------------------------------------------------


class AgentArgument(BaseModel):
    """
    A single argument or critique produced by a debater agent.

    Each debater must decompose its reasoning into discrete, auditable
    argument blocks — no free-form prose allowed.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    claim: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description=(
            "The core claim (e.g., 'Deploying a dedicated Redis cluster "
            "increases monthly cost by ~$800 but eliminates the DB-read "
            "bottleneck')."
        ),
    )
    evidence: str = Field(
        ...,
        min_length=10,
        max_length=2000,
        description=("Supporting evidence — may reference RAG context or industry benchmarks."),
    )
    confidence: Confidence = Field(
        ...,
        description="Self-assessed confidence in this argument.",
    )
    affected_components: list[str] = Field(
        default_factory=list,
        description=(
            "IDs of architecture graph nodes affected by this argument. "
            "Enables the blast-radius visualisation on the frontend."
        ),
    )


class CritiquePoint(BaseModel):
    """A specific critique directed at an opponent's argument."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    target_agent: str = Field(
        ...,
        description="ID of the agent being critiqued.",
    )
    target_claim_summary: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Brief summary of the opponent's claim being refuted.",
    )
    rebuttal: str = Field(
        ...,
        min_length=10,
        max_length=1500,
        description="The counter-argument or rebuttal.",
    )


class DebaterOutput(BaseModel):
    """
    Complete output of a single debater agent for one debate round.

    The validation node (Phase 8) deserialises the LLM's raw JSON into
    this model. If validation fails, a retry is triggered.
    """

    model_config = ConfigDict(extra="forbid")

    agent_id: AgentRole = Field(
        ...,
        description="Which agent produced this output.",
    )
    round_number: int = Field(
        ...,
        ge=1,
        description="The debate round this output belongs to.",
    )
    proposed_architecture: str = Field(
        ...,
        min_length=10,
        max_length=3000,
        description=("The agent's proposed architectural stance or modification for this round."),
    )
    primary_tradeoff: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description=("The single most important trade-off the agent wants the Judge to consider."),
    )
    arguments: list[AgentArgument] = Field(
        ...,
        min_length=1,
        description="Decomposed arguments supporting the proposal.",
    )
    critique_of_opponents: list[CritiquePoint] = Field(
        default_factory=lambda: list[CritiquePoint](),
        description=("Critiques of other agents' positions. Empty in round 1 (no prior context)."),
    )
    concessions: list[str] = Field(
        default_factory=list,
        description=(
            "Points from opponents that this agent concedes are valid. Encourages convergence."
        ),
    )


# ---------------------------------------------------------------------------
# Judge Output Schemas
# ---------------------------------------------------------------------------


class TradeOffEntry(BaseModel):
    """
    One row in the Judge's trade-off matrix.

    Maps a specific architectural decision to its costs, benefits, and
    risk profile across the three dimensions.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description=(
            "The architectural decision being evaluated "
            "(e.g., 'Use Aurora Serverless instead of RDS Provisioned')."
        ),
    )
    cost_impact: str = Field(
        ...,
        description="Impact on cost (e.g., '+$200/mo', 'neutral', '-30%').",
    )
    security_impact: str = Field(
        ...,
        description="Impact on security posture.",
    )
    scalability_impact: str = Field(
        ...,
        description="Impact on scalability / availability.",
    )
    risk_severity: Severity = Field(
        ...,
        description="Overall risk severity of this decision.",
    )
    pareto_dominant: bool = Field(
        ...,
        description=(
            "True if this decision is Pareto-dominant (improves at least "
            "one dimension without degrading any other)."
        ),
    )
    cost_score: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Normalized cost efficiency score (0-100).",
    )
    security_score: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Normalized zero-trust security score (0-100).",
    )
    scalability_score: float | None = Field(
        default=None,
        ge=0.0,
        le=100.0,
        description="Normalized scalability and resilience score (0-100).",
    )


class Mitigation(BaseModel):
    """A mandatory remediation action attached to a trade-off decision."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision_ref: str = Field(
        ...,
        description="The trade-off decision this mitigation addresses.",
    )
    action: str = Field(
        ...,
        min_length=10,
        max_length=1000,
        description="Description of the required remediation action.",
    )
    priority: Severity = Field(
        ...,
        description="Urgency of this mitigation.",
    )
    owner_suggestion: str = Field(
        default="",
        max_length=256,
        description="Suggested team or role to own implementation.",
    )


class JudgeOutput(BaseModel):
    """
    The Judge agent's final Pareto-optimal synthesis.

    This is the terminal output of the debate graph. It strictly avoids
    conversational summaries — only structured trade-off data is emitted.
    """

    model_config = ConfigDict(extra="forbid")

    recommended_architecture: str = Field(
        ...,
        min_length=20,
        max_length=5000,
        description=(
            "The synthesized architecture recommendation — a Pareto-optimal "
            "blend of cost, security, and scalability trade-offs."
        ),
    )
    trade_off_matrix: list[TradeOffEntry] = Field(
        ...,
        min_length=1,
        description="The core trade-off matrix rows.",
    )
    sacrificed_metrics: list[str] = Field(
        default_factory=list,
        description=(
            "Dimensions explicitly sacrificed in the recommendation "
            "(e.g., 'cost efficiency in favour of zero-trust security')."
        ),
    )
    mandatory_mitigations: list[Mitigation] = Field(
        default_factory=lambda: list[Mitigation](),
        description="Actions required to offset known risks.",
    )
    consensus_points: list[str] = Field(
        default_factory=list,
        description=("Points on which all debaters agreed. These require no further analysis."),
    )
    unresolved_tensions: list[str] = Field(
        default_factory=list,
        description=(
            "Trade-offs where no Pareto-dominant solution exists. Flagged for human review."
        ),
    )
    debate_summary: str = Field(
        default="",
        max_length=3000,
        description=(
            "High-level summary of how the debate converged (or didn't). "
            "Kept short — the matrix is the primary output."
        ),
    )
