"""
core/graphs/__init__.py

Phase 7 — LangGraph State Machine Construction

Exports the LangGraph state machine components, context injection utilities,
and node functions for the Multi-Agent Consensus & Argumentation Engine.
"""

from .context_injection import (
    ContextInjector,
    build_persona_rag_queries,
    convert_retrieval_result_to_context,
    extract_architecture_keywords,
    rag_context_node,
)
from .debate_graph import (
    ALL_DEBATER_NODES,
    NODE_CONTEXT_INJECTION,
    NODE_COST_OPTIMIST,
    NODE_SCALABILITY_REALIST,
    NODE_SECURITY_PARANOID,
    DebateGraphBuilder,
    create_debate_graph,
    create_initial_debate_state,
    run_debate_graph,
    run_debate_graph_async,
)

__all__ = [
    "ALL_DEBATER_NODES",
    "NODE_CONTEXT_INJECTION",
    "NODE_COST_OPTIMIST",
    "NODE_SCALABILITY_REALIST",
    "NODE_SECURITY_PARANOID",
    "ContextInjector",
    "DebateGraphBuilder",
    "build_persona_rag_queries",
    "convert_retrieval_result_to_context",
    "create_debate_graph",
    "create_initial_debate_state",
    "extract_architecture_keywords",
    "rag_context_node",
    "run_debate_graph",
    "run_debate_graph_async",
]
