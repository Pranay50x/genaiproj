"""
models/

Pydantic schemas and TypedDicts for all data structures.

Modules:
  - input_schemas.py   — Pydantic models for system design input (text + Mermaid.js)
  - graph_state.py     — DebateState TypedDict for LangGraph state machine
  - agent_output.py    — Strict JSON schema required from each debating agent

Conventions:
  - All I/O types MUST be defined here — never define schemas inline in routers.
  - Use Pydantic v2 model_config for strict validation.
  - TypedDicts (for LangGraph state) go in graph_state.py only.
"""

from models.agent_output import (
    AgentArgument,
    AgentRole,
    Confidence,
    CritiquePoint,
    DebaterOutput,
    JudgeOutput,
    Mitigation,
    Severity,
    TradeOffEntry,
)
from models.graph_state import (
    DebateMessage,
    DebateState,
    RetrievedContext,
    ValidationResult,
)
from models.input_schemas import (
    AnalysisScope,
    ArchitectureGraph,
    GraphEdge,
    GraphNode,
    InputFormat,
    SystemDesignInput,
)

__all__ = [
    # input_schemas
    "AnalysisScope",
    "ArchitectureGraph",
    "GraphEdge",
    "GraphNode",
    "InputFormat",
    "SystemDesignInput",
    # graph_state
    "DebateMessage",
    "DebateState",
    "RetrievedContext",
    "ValidationResult",
    # agent_output
    "AgentArgument",
    "AgentRole",
    "Confidence",
    "CritiquePoint",
    "DebaterOutput",
    "JudgeOutput",
    "Mitigation",
    "Severity",
    "TradeOffEntry",
]
