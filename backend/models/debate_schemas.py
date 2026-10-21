"""
models/debate_schemas.py

Phase 10 — Debate API Request/Response Schemas

Pydantic models for the Graph Execution and Streaming endpoints:
  - ``DebateRequest``        — Input payload for POST /debate/run and /debate/stream
  - ``DebateResponse``       — Final result from a completed debate
  - ``DebateStreamEvent``    — A single SSE event payload during streaming
  - ``DebateErrorResponse``  — Structured error output for debate failures
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from models.agent_output import JudgeOutput
from models.input_schemas import AnalysisScope, InputFormat

# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class DebateMode(StrEnum):
    """Execution topology for the debate graph."""

    PARALLEL = "parallel"
    SEQUENTIAL = "sequential"


class StreamEventType(StrEnum):
    """Discriminator for SSE event payloads."""

    DEBATE_STARTED = "debate_started"
    ROUND_STARTED = "round_started"
    NODE_STARTED = "node_started"
    NODE_COMPLETED = "node_completed"
    ROUND_COMPLETED = "round_completed"
    VALIDATION_RESULT = "validation_result"
    JUDGE_STARTED = "judge_started"
    JUDGE_COMPLETED = "judge_completed"
    DEBATE_COMPLETED = "debate_completed"
    ERROR = "error"


# ---------------------------------------------------------------------------
# Request Schema
# ---------------------------------------------------------------------------


class DebateRequest(BaseModel):
    """Input payload for the debate execution endpoints.

    Mirrors ``SystemDesignInput`` fields while adding execution parameters
    (mode, include_judge) that are API-layer concerns rather than domain
    model concerns.
    """

    model_config = ConfigDict(
        extra="forbid",
        json_schema_extra={
            "examples": [
                {
                    "description": (
                        "A three-tier web application with an API gateway, "
                        "a Node.js backend, and a PostgreSQL database."
                    ),
                    "input_format": "text",
                    "analysis_scope": "full",
                    "max_rounds": 3,
                    "mode": "parallel",
                    "include_judge": True,
                },
            ],
        },
    )

    description: str = Field(
        ...,
        min_length=10,
        max_length=10_000,
        description="Architecture description — free-form text or Mermaid.js diagram.",
    )
    input_format: InputFormat = Field(
        default=InputFormat.TEXT,
        description="Format of the description field.",
    )
    analysis_scope: AnalysisScope = Field(
        default=AnalysisScope.FULL,
        description="Which trade-off dimensions to analyse.",
    )
    max_rounds: int = Field(
        default=3,
        ge=1,
        le=5,
        description="Maximum debate rounds before Judge synthesis.",
    )
    mode: DebateMode = Field(
        default=DebateMode.PARALLEL,
        description="Execution topology: 'parallel' (fan-out) or 'sequential'.",
    )
    include_judge: bool = Field(
        default=True,
        description="Whether to run Judge synthesis after debate concludes.",
    )


# ---------------------------------------------------------------------------
# Response Schemas
# ---------------------------------------------------------------------------


class DebateTranscriptEntry(BaseModel):
    """A single debate transcript entry in the response."""

    model_config = ConfigDict(extra="forbid")

    agent_id: str = Field(..., description="Agent that produced this entry.")
    round_number: int = Field(..., ge=1, description="Debate round number.")
    content: str = Field(..., description="Argument or synthesis text.")
    is_valid: bool = Field(default=True, description="Validation status.")


class DebateResponse(BaseModel):
    """Complete response from a finished debate run.

    Contains the final trade-off matrix (if Judge was included),
    the debate transcript, and execution metadata.
    """

    model_config = ConfigDict(extra="forbid")

    status: str = Field(
        ...,
        description="Outcome status: 'completed', 'error'.",
    )
    total_rounds: int = Field(
        ...,
        ge=0,
        description="Number of debate rounds executed.",
    )
    transcript: list[DebateTranscriptEntry] = Field(
        default_factory=lambda: list[DebateTranscriptEntry](),
        description="Full debate transcript entries.",
    )
    final_matrix: JudgeOutput | None = Field(
        default=None,
        description="Judge's Pareto trade-off matrix (None if Judge was excluded).",
    )
    error: str | None = Field(
        default=None,
        description="Error message if the debate failed.",
    )


# ---------------------------------------------------------------------------
# SSE Stream Event
# ---------------------------------------------------------------------------


class DebateStreamEvent(BaseModel):
    """Payload for a single Server-Sent Event during streaming.

    The ``event_type`` discriminator tells the client what happened;
    ``data`` carries event-specific information.
    """

    model_config = ConfigDict(extra="forbid")

    event_type: StreamEventType = Field(
        ...,
        description="Type of stream event.",
    )
    node_name: str | None = Field(
        default=None,
        description="Graph node that emitted this event.",
    )
    round_number: int | None = Field(
        default=None,
        ge=1,
        description="Current debate round (if applicable).",
    )
    data: dict[str, object] = Field(
        default_factory=dict,
        description="Event-specific payload.",
    )


# ---------------------------------------------------------------------------
# Error Response
# ---------------------------------------------------------------------------


class DebateErrorResponse(BaseModel):
    """Structured error response for debate endpoint failures."""

    model_config = ConfigDict(extra="forbid")

    error: str = Field(
        ...,
        description="Machine-readable error category.",
    )
    detail: str = Field(
        ...,
        description="Human-readable error description.",
    )
    status_code: int = Field(
        ...,
        ge=400,
        le=599,
        description="HTTP status code.",
    )
