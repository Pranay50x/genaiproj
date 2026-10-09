"""
models/mermaid_schemas.py

Phase 5 — Mermaid Diagram Parsing Schemas

Pydantic models for the Mermaid.js AST representation and the
parse/compile API request/response payloads.

Conventions:
  - All I/O types are defined here — not inline in routers (per CLAUDE.md).
  - Request models validate user input with constraints.
  - AST models represent the parsed structure of Mermaid diagrams.
"""

from __future__ import annotations

from enum import StrEnum

from pydantic import BaseModel, ConfigDict, Field

from models.input_schemas import ArchitectureGraph


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------


class MermaidDirection(StrEnum):
    """Graph layout direction in a Mermaid flowchart/graph diagram."""

    TD = "TD"
    TB = "TB"
    BT = "BT"
    RL = "RL"
    LR = "LR"


class MermaidNodeShape(StrEnum):
    """Visual shape of a node in the Mermaid diagram."""

    RECTANGLE = "rectangle"
    ROUNDED = "rounded"
    STADIUM = "stadium"
    CIRCLE = "circle"
    DIAMOND = "diamond"
    CYLINDER = "cylinder"
    PARALLELOGRAM = "parallelogram"
    PARALLELOGRAM_ALT = "parallelogram_alt"
    SUBROUTINE = "subroutine"
    ASYMMETRIC = "asymmetric"
    HEXAGON = "hexagon"
    DEFAULT = "default"


class MermaidEdgeType(StrEnum):
    """Line style of an edge in the Mermaid diagram."""

    ARROW = "arrow"
    OPEN = "open"
    DOTTED = "dotted"
    THICK = "thick"


# ---------------------------------------------------------------------------
# AST Node Types
# ---------------------------------------------------------------------------


class MermaidNode(BaseModel):
    """A single parsed node from a Mermaid diagram."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(
        ...,
        min_length=1,
        max_length=128,
        description="Unique node identifier from the diagram.",
    )
    label: str = Field(
        ...,
        min_length=1,
        max_length=256,
        description="Human-readable display label.",
    )
    shape: MermaidNodeShape = Field(
        default=MermaidNodeShape.DEFAULT,
        description="Visual shape determined by the delimiter syntax.",
    )


class MermaidEdge(BaseModel):
    """A single parsed edge from a Mermaid diagram."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source: str = Field(
        ...,
        min_length=1,
        description="Source node ID.",
    )
    target: str = Field(
        ...,
        min_length=1,
        description="Target node ID.",
    )
    label: str | None = Field(
        default=None,
        max_length=256,
        description="Optional edge label (e.g., 'HTTP', 'gRPC').",
    )
    edge_type: MermaidEdgeType = Field(
        default=MermaidEdgeType.ARROW,
        description="Edge line style.",
    )


class MermaidSubgraph(BaseModel):
    """A subgraph grouping from a Mermaid diagram."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    id: str = Field(
        ...,
        min_length=1,
        description="Subgraph identifier.",
    )
    title: str = Field(
        ...,
        min_length=1,
        description="Subgraph display title.",
    )
    node_ids: list[str] = Field(
        default_factory=lambda: list[str](),
        description="IDs of nodes contained within this subgraph.",
    )


# ---------------------------------------------------------------------------
# Full AST
# ---------------------------------------------------------------------------


class MermaidAST(BaseModel):
    """Abstract Syntax Tree produced by parsing a Mermaid diagram."""

    model_config = ConfigDict(extra="forbid")

    diagram_type: str = Field(
        ...,
        description="Diagram keyword: 'graph' or 'flowchart'.",
    )
    direction: MermaidDirection = Field(
        ...,
        description="Graph layout direction (TD, TB, BT, RL, LR).",
    )
    nodes: list[MermaidNode] = Field(
        default_factory=lambda: list[MermaidNode](),
        description="All parsed nodes.",
    )
    edges: list[MermaidEdge] = Field(
        default_factory=lambda: list[MermaidEdge](),
        description="All parsed edges.",
    )
    subgraphs: list[MermaidSubgraph] = Field(
        default_factory=lambda: list[MermaidSubgraph](),
        description="Subgraph groupings.",
    )


# ---------------------------------------------------------------------------
# API Request / Response
# ---------------------------------------------------------------------------


class MermaidParseRequest(BaseModel):
    """Request payload for the Mermaid parsing endpoint."""

    model_config = ConfigDict(extra="forbid")

    mermaid_code: str = Field(
        ...,
        min_length=10,
        max_length=50_000,
        description=(
            "Raw Mermaid.js diagram code to parse. "
            "Supports graph/flowchart diagram types."
        ),
    )


class MermaidParseResponse(BaseModel):
    """Response payload from the Mermaid parsing endpoint."""

    model_config = ConfigDict(extra="forbid")

    ast: MermaidAST = Field(
        ...,
        description="The parsed Abstract Syntax Tree.",
    )
    graph: ArchitectureGraph = Field(
        ...,
        description=(
            "Compiled architecture graph (nodes + edges) for "
            "injection into the LangGraph state."
        ),
    )
    node_count: int = Field(
        ...,
        ge=0,
        description="Number of nodes in the parsed diagram.",
    )
    edge_count: int = Field(
        ...,
        ge=0,
        description="Number of edges in the parsed diagram.",
    )
