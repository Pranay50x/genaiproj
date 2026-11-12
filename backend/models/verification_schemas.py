"""
models/verification_schemas.py

Pydantic models for debate verification & mathematical audit:
  - ``VerificationSeverity``  - Severity level for verification findings
  - ``VerificationCategory``  - Functional category of the check
  - ``VerificationCheck``     - Individual audit check result
  - ``ParetoProofRow``        - Formal pairwise Pareto dominance verification row
  - ``VerificationRequest``   - Payload for POST /debate/verify
  - ``VerificationResponse``  - Complete verification audit report
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from models.agent_output import JudgeOutput
from models.debate_schemas import DebateTranscriptEntry


class VerificationSeverity(StrEnum):
    """Severity of a verification finding."""

    PASS = "pass"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"


class VerificationCategory(StrEnum):
    """Category of the verification check."""

    MATH = "math"
    CONSISTENCY = "consistency"
    COMPLETENESS = "completeness"
    LOGIC = "logic"


class VerificationCheck(BaseModel):
    """A single audit check outcome."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(..., description="Unique check identifier")
    name: str = Field(..., description="Human-readable check title")
    category: VerificationCategory = Field(..., description="Check category")
    severity: VerificationSeverity = Field(..., description="Check status")
    message: str = Field(..., description="High-level check summary")
    details: str | None = Field(default=None, description="Detailed evidence or trace")


class ParetoProofRow(BaseModel):
    """Pairwise Pareto dominance evaluation for one decision candidate."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    decision_index: int = Field(..., description="0-indexed candidate row")
    decision: str = Field(..., description="Decision summary text")
    cost_score: float = Field(..., description="Normalized cost score [0, 100]")
    security_score: float = Field(..., description="Normalized security score [0, 100]")
    scalability_score: float = Field(..., description="Normalized scalability score [0, 100]")
    claimed_pareto: bool = Field(..., description="Pareto flag asserted by the Judge")
    actual_pareto: bool = Field(..., description="Formally proven Pareto-optimality")
    dominated_by_indices: list[int] = Field(
        default_factory=lambda: list[int](),
        description="Indices of candidates strictly dominating this one",
    )
    dominates_indices: list[int] = Field(
        default_factory=lambda: list[int](),
        description="Indices of candidates strictly dominated by this one",
    )
    mismatch: bool = Field(
        ..., description="True if claimed Pareto status contradicts formal mathematical proof"
    )


class VerificationRequest(BaseModel):
    """Input payload to POST /debate/verify."""

    model_config = ConfigDict(extra="forbid")

    transcript: list[DebateTranscriptEntry] = Field(
        default_factory=lambda: list[DebateTranscriptEntry](),
        description="Debate transcript entries to verify",
    )
    final_matrix: JudgeOutput | None = Field(
        default=None, description="Judge's synthesis matrix to audit"
    )
    weights: dict[str, float] | None = Field(
        default=None, description="MODA utility weights: cost, security, scalability"
    )


class VerificationResponse(BaseModel):
    """Complete verification audit result."""

    model_config = ConfigDict(extra="forbid")

    overall_verdict: str = Field(
        ..., description="Overall status: 'verified', 'warnings', or 'errors'"
    )
    total_checks: int = Field(..., ge=0, description="Total checks executed")
    pass_count: int = Field(..., ge=0, description="Passed checks count")
    warning_count: int = Field(..., ge=0, description="Warning checks count")
    error_count: int = Field(..., ge=0, description="Error checks count")
    info_count: int = Field(..., ge=0, description="Info checks count")
    checks: list[VerificationCheck] = Field(
        default_factory=lambda: list[VerificationCheck](), description="Detailed check items"
    )
    pareto_proofs: list[ParetoProofRow] = Field(
        default_factory=lambda: list[ParetoProofRow](),
        description="Mathematical Pareto dominance rows",
    )
    timestamp: str = Field(..., description="ISO 8601 audit timestamp")
