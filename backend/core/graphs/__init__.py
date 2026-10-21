"""
core/graphs/__init__.py

Phase 7, 8 & 9 — LangGraph State Machine, Routing, Validation & Judge Synthesis

Exports the LangGraph state machine components, context injection utilities,
adversarial edge routing, output validation, and Judge Pareto synthesis.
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
from .routing import (
    CIRCULAR_LOGIC_THRESHOLD,
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_ROUNDS,
    NODE_INCREMENT_ROUND,
    NODE_JUDGE,
    NODE_VALIDATION,
    ROUTE_CONTINUE,
    ROUTE_END,
    OutputValidator,
    RoutedDebateGraphBuilder,
    compute_word_overlap,
    create_routed_debate_graph,
    create_synthesized_debate_graph,
    increment_round_node,
    run_routed_debate,
    run_routed_debate_async,
    run_synthesized_debate,
    run_synthesized_debate_async,
    should_continue_debate,
    validation_node,
)

__all__ = [
    "ALL_DEBATER_NODES",
    "CIRCULAR_LOGIC_THRESHOLD",
    "DEFAULT_MAX_RETRIES",
    "DEFAULT_MAX_ROUNDS",
    "NODE_CONTEXT_INJECTION",
    "NODE_COST_OPTIMIST",
    "NODE_INCREMENT_ROUND",
    "NODE_JUDGE",
    "NODE_SCALABILITY_REALIST",
    "NODE_SECURITY_PARANOID",
    "NODE_VALIDATION",
    "ROUTE_CONTINUE",
    "ROUTE_END",
    "ContextInjector",
    "DebateGraphBuilder",
    "OutputValidator",
    "RoutedDebateGraphBuilder",
    "build_persona_rag_queries",
    "compute_word_overlap",
    "convert_retrieval_result_to_context",
    "create_debate_graph",
    "create_initial_debate_state",
    "create_routed_debate_graph",
    "create_synthesized_debate_graph",
    "extract_architecture_keywords",
    "increment_round_node",
    "rag_context_node",
    "run_debate_graph",
    "run_debate_graph_async",
    "run_routed_debate",
    "run_routed_debate_async",
    "run_synthesized_debate",
    "run_synthesized_debate_async",
    "should_continue_debate",
    "validation_node",
]
