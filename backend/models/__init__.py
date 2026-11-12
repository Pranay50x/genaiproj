"""
models/

Pydantic schemas and TypedDicts for all data structures.

Modules:
  - input_schemas.py   — Pydantic models for system design input (text + Mermaid.js)
  - graph_state.py     — DebateState TypedDict for LangGraph state machine
  - agent_output.py    — Strict JSON schema required from each debating agent
  - retrieval.py       — Retrieval API request/response schemas (Phase 4)
  - mermaid_schemas.py — Mermaid Diagram Parsing Schemas (Phase 5)
  - persona_schemas.py — Agent persona configuration schemas (Phase 6)

Conventions:
  - All I/O types MUST be defined here — never define schemas inline in routers.
  - Use Pydantic v2 model_config for strict validation.
  - TypedDicts (for LangGraph state) go in graph_state.py only.
"""

from .agent_output import (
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
from .debate_schemas import (
    DebateErrorResponse,
    DebateMode,
    DebateRequest,
    DebateResponse,
    DebateStreamEvent,
    DebateTranscriptEntry,
    StreamEventType,
)
from .graph_state import (
    DebateMessage,
    DebateState,
    RetrievedContext,
    ValidationResult,
    merge_context_lists,
    merge_transcripts,
    merge_validations,
)
from .input_schemas import (
    AnalysisScope,
    ArchitectureGraph,
    GraphEdge,
    GraphNode,
    InputFormat,
    SystemDesignInput,
)
from .mermaid_schemas import (
    MermaidAST,
    MermaidDirection,
    MermaidEdge,
    MermaidEdgeType,
    MermaidNode,
    MermaidNodeShape,
    MermaidParseRequest,
    MermaidParseResponse,
    MermaidSubgraph,
)
from .persona_schemas import (
    AnalysisDimension,
    PenaltyPattern,
    PersonaConfig,
    PersonaType,
    RAGQueryHint,
    RewardPattern,
    ScoringWeight,
)
from .retrieval import (
    CollectionStatusResponse,
    IngestionTriggerResponse,
    RetrievalRequest,
    RetrievalResponse,
    RetrievedSnippet,
)
from .verification_schemas import (
    ParetoProofRow,
    VerificationCategory,
    VerificationCheck,
    VerificationRequest,
    VerificationResponse,
    VerificationSeverity,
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
    "merge_context_lists",
    "merge_transcripts",
    "merge_validations",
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
    # retrieval (Phase 4)
    "CollectionStatusResponse",
    "IngestionTriggerResponse",
    "RetrievalRequest",
    "RetrievalResponse",
    "RetrievedSnippet",
    # mermaid_schemas (Phase 5)
    "MermaidAST",
    "MermaidDirection",
    "MermaidEdge",
    "MermaidEdgeType",
    "MermaidNode",
    "MermaidNodeShape",
    "MermaidParseRequest",
    "MermaidParseResponse",
    "MermaidSubgraph",
    # persona_schemas (Phase 6)
    "AnalysisDimension",
    "PenaltyPattern",
    "PersonaConfig",
    "PersonaType",
    "RAGQueryHint",
    "RewardPattern",
    "ScoringWeight",
    # debate_schemas (Phase 10)
    "DebateErrorResponse",
    "DebateMode",
    "DebateRequest",
    "DebateResponse",
    "DebateStreamEvent",
    "DebateTranscriptEntry",
    "StreamEventType",
    # verification_schemas
    "ParetoProofRow",
    "VerificationCategory",
    "VerificationCheck",
    "VerificationRequest",
    "VerificationResponse",
    "VerificationSeverity",
]
