"""
models/input_schemas.py

Pydantic models for system design inputs to the Multi-Agent Consensus
& Argumentation Engine.

Supports two input modalities:
  1. Plain-text architecture descriptions.
  2. Mermaid.js declarative diagram code.

The models enforce strict validation via Pydantic v2 and are used
by routers and the LangGraph state machine.
"""

from __future__ import annotations

import re
from enum import StrEnum
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, model_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class InputFormat(StrEnum):
    """Supported input formats for architecture descriptions."""

    TEXT = "text"
    MERMAID = "mermaid"


class AnalysisScope(StrEnum):
    """
    Scope of the trade-off analysis.

    Controls which dimensions the debater agents focus on.
    """

    FULL = "full"              # All three agents participate
    COST_VS_SECURITY = "cost_vs_security"
    COST_VS_SCALABILITY = "cost_vs_scalability"
    SECURITY_VS_SCALABILITY = "security_vs_scalability"


# ---------------------------------------------------------------------------
# Graph Topology (parsed from Mermaid or derived from text)
# ---------------------------------------------------------------------------


class GraphNode(BaseModel):
    """A single node in the architecture graph."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Unique identifier for this node (e.g., 'api-gateway', 'db-primary').",
    )
    label: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Human-readable label displayed in the graph.",
    )
    node_type: str | None = Field(
        default=None,
        max_length=64,
        description=(
            "Optional type classification (e.g., 'service', 'database', 'queue', "
            "'load-balancer', 'cache')."
        ),
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Arbitrary key-value metadata attached to the node.",
    )


class GraphEdge(BaseModel):
    """A directed edge between two nodes in the architecture graph."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str = Field(
        ...,
        min_length=1,
        description="ID of the source node.",
    )
    target: str = Field(
        ...,
        min_length=1,
        description="ID of the target node.",
    )
    label: str | None = Field(
        default=None,
        max_length=256,
        description="Optional label describing the relationship (e.g., 'HTTP', 'gRPC', 'pub/sub').",
    )
    edge_type: str | None = Field(
        default=None,
        max_length=64,
        description="Optional type classification (e.g., 'sync', 'async', 'data-flow').",
    )


class ArchitectureGraph(BaseModel):
    """
    Parsed graph representation of the system architecture.

    Produced by Phase 5 (Mermaid parser) or derived from text input by
    the LLM during Phase 7.
    """

    model_config = ConfigDict(extra="forbid")

    nodes: list[GraphNode] = Field(
        default_factory=list,
        description="All nodes in the architecture.",
    )
    edges: list[GraphEdge] = Field(
        default_factory=list,
        description="All directed edges in the architecture.",
    )

    @model_validator(mode="after")
    def validate_edge_references(self) -> ArchitectureGraph:
        """Ensure every edge references nodes that actually exist."""
        node_ids = {node.id for node in self.nodes}
        for edge in self.edges:
            if edge.source not in node_ids:
                msg = (
                    f"Edge source '{edge.source}' does not match any node ID. "
                    f"Available IDs: {sorted(node_ids)}"
                )
                raise ValueError(msg)
            if edge.target not in node_ids:
                msg = (
                    f"Edge target '{edge.target}' does not match any node ID. "
                    f"Available IDs: {sorted(node_ids)}"
                )
                raise ValueError(msg)
        return self


# ---------------------------------------------------------------------------
# Primary Input Model
# ---------------------------------------------------------------------------

# Regex heuristic to detect Mermaid.js diagram blocks.
_MERMAID_PATTERN = re.compile(
    r"^\s*(graph\s+(TD|TB|BT|RL|LR)|flowchart\s+(TD|TB|BT|RL|LR)|sequenceDiagram|classDiagram|stateDiagram|erDiagram|gantt|pie|gitgraph)",
    re.MULTILINE,
)


class SystemDesignInput(BaseModel):
    """
    Primary input payload for a debate run.

    The user submits either a plain-text architecture description or a
    Mermaid.js diagram. The ``input_format`` field can be set explicitly
    or auto-detected via ``auto_detect_format()``.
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
                },
                {
                    "description": (
                        "graph TD\n"
                        "  A[API Gateway] --> B[Auth Service]\n"
                        "  A --> C[Order Service]\n"
                        "  C --> D[(PostgreSQL)]"
                    ),
                    "input_format": "mermaid",
                },
            ]
        },
    )

    description: str = Field(
        ...,
        min_length=10,
        max_length=10_000,
        description=(
            "The architecture description — either free-form text or a "
            "Mermaid.js diagram string."
        ),
    )

    input_format: InputFormat = Field(
        default=InputFormat.TEXT,
        description=(
            "The format of the description field. Set to 'mermaid' if the "
            "description contains a Mermaid.js diagram. Defaults to 'text'."
        ),
    )

    analysis_scope: AnalysisScope = Field(
        default=AnalysisScope.FULL,
        description=(
            "Which trade-off dimensions to analyze. 'full' engages all three "
            "debater agents."
        ),
    )

    max_debate_rounds: Annotated[int, Field(ge=1, le=5)] = Field(
        default=3,
        description="Maximum number of debate rounds before the Judge synthesizes.",
    )

    architecture_graph: ArchitectureGraph | None = Field(
        default=None,
        description=(
            "Pre-parsed graph of the architecture. If provided, the Mermaid "
            "parser is skipped. Typically populated by the Phase 5 pipeline."
        ),
    )

    # ----- Convenience methods -----

    @model_validator(mode="after")
    def auto_detect_format(self) -> SystemDesignInput:
        """
        If the user hasn't explicitly set `input_format` but the description
        looks like Mermaid syntax, switch to ``InputFormat.MERMAID``.
        """
        if self.input_format == InputFormat.TEXT and _MERMAID_PATTERN.search(
            self.description
        ):
            object.__setattr__(self, "input_format", InputFormat.MERMAID)
        return self

    @property
    def is_mermaid(self) -> bool:
        """True if the input is a Mermaid.js diagram."""
        return self.input_format == InputFormat.MERMAID

    @property
    def participating_agents(self) -> list[str]:
        """Return the agent personas active for the chosen analysis scope."""
        scope_map: dict[AnalysisScope, list[str]] = {
            AnalysisScope.FULL: [
                "cost_optimist",
                "security_paranoid",
                "scalability_realist",
            ],
            AnalysisScope.COST_VS_SECURITY: ["cost_optimist", "security_paranoid"],
            AnalysisScope.COST_VS_SCALABILITY: [
                "cost_optimist",
                "scalability_realist",
            ],
            AnalysisScope.SECURITY_VS_SCALABILITY: [
                "security_paranoid",
                "scalability_realist",
            ],
        }
        return scope_map[self.analysis_scope]
