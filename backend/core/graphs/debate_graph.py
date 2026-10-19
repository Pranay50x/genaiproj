"""
core/graphs/debate_graph.py

Phase 7 — LangGraph State Machine Construction for Multi-Agent Debate

Constructs and compiles the core LangGraph state machine orchestrating the
adversarial debate between Cost-Optimist, Security-Paranoid, and Scalability-Realist
agents, grounded by RAG context retrieved from ChromaDB.

Key components:
  - ``DebateGraphBuilder``         — Fluent builder for debate StateGraph topologies.
  - ``create_debate_graph``        — Convenience factory returning compiled graph.
  - ``create_initial_debate_state`` — Factory for fully initialized DebateState.
  - ``run_debate_graph``           — Sync runner executing a debate graph turn.
  - ``run_debate_graph_async``     — Async runner executing a debate graph turn.
"""

from __future__ import annotations

import logging
from typing import Any, cast

from langgraph.graph import END, START, StateGraph

from core.agents.groq_client import GroqDebaterClient
from core.agents.nodes import create_async_debater_node, create_debater_node
from core.graphs.context_injection import ContextInjector, rag_context_node
from models.agent_output import AgentRole
from models.graph_state import DebateState
from models.input_schemas import AnalysisScope

logger = logging.getLogger(__name__)

# Node name constants
NODE_CONTEXT_INJECTION = "context_injection"
NODE_COST_OPTIMIST = "cost_optimist"
NODE_SECURITY_PARANOID = "security_paranoid"
NODE_SCALABILITY_REALIST = "scalability_realist"

ALL_DEBATER_NODES = [
    NODE_COST_OPTIMIST,
    NODE_SECURITY_PARANOID,
    NODE_SCALABILITY_REALIST,
]


def create_initial_debate_state(
    description: str,
    input_format: str = "text",
    analysis_scope: str = AnalysisScope.FULL.value,
    max_rounds: int = 3,
    architecture_graph: dict[str, object] | None = None,
) -> DebateState:
    """
    Create a clean, fully initialized DebateState dict.

    Args:
        description: Architecture description text or Mermaid diagram string.
        input_format: "text" | "mermaid".
        analysis_scope: AnalysisScope enum value.
        max_rounds: Maximum debate rounds (default 3).
        architecture_graph: Optional pre-parsed ArchitectureGraph dict.

    Returns:
        Properly typed DebateState.
    """
    scope_agent_map: dict[str, list[str]] = {
        AnalysisScope.FULL.value: [
            AgentRole.COST_OPTIMIST.value,
            AgentRole.SECURITY_PARANOID.value,
            AgentRole.SCALABILITY_REALIST.value,
        ],
        AnalysisScope.COST_VS_SECURITY.value: [
            AgentRole.COST_OPTIMIST.value,
            AgentRole.SECURITY_PARANOID.value,
        ],
        AnalysisScope.COST_VS_SCALABILITY.value: [
            AgentRole.COST_OPTIMIST.value,
            AgentRole.SCALABILITY_REALIST.value,
        ],
        AnalysisScope.SECURITY_VS_SCALABILITY.value: [
            AgentRole.SECURITY_PARANOID.value,
            AgentRole.SCALABILITY_REALIST.value,
        ],
    }

    active_agents = scope_agent_map.get(
        analysis_scope,
        [
            AgentRole.COST_OPTIMIST.value,
            AgentRole.SECURITY_PARANOID.value,
            AgentRole.SCALABILITY_REALIST.value,
        ],
    )

    state: DebateState = {
        "input_description": description,
        "input_format": input_format,
        "analysis_scope": analysis_scope,
        "active_agents": active_agents,
        "current_round": 1,
        "max_rounds": max_rounds,
        "is_complete": False,
        "rag_context": [],
        "transcript": [],
        "validations": [],
    }

    if architecture_graph is not None:
        state["architecture_graph"] = architecture_graph

    return state


class DebateGraphBuilder:
    """
    Builder for assembling and compiling the LangGraph debate state machine.

    Supports both parallel fan-out (Groq high-speed parallel inference)
    and sequential execution pipelines.
    """

    def __init__(
        self,
        llm_client: GroqDebaterClient | None = None,
        injector: ContextInjector | None = None,
        is_async: bool = False,
    ) -> None:
        """
        Initialize the graph builder.

        Args:
            llm_client: Client for Groq text generation. Defaults to standard client.
            injector: Context injector instance for ChromaDB retrieval.
            is_async: Whether to construct an async-native state graph.
        """
        self._client = llm_client or GroqDebaterClient()
        self._injector = injector or ContextInjector()
        self._is_async = is_async
        self._builder: Any = StateGraph(DebateState)

    @property
    def builder(self) -> object:
        """The underlying LangGraph StateGraph instance."""
        return self._builder

    def register_nodes(self) -> DebateGraphBuilder:
        """Register the context injection and debater agent nodes."""
        injector = self._injector
        client = self._client

        # 1. RAG Context Injection Node
        def context_node(state: DebateState) -> dict[str, object]:
            return rag_context_node(state, injector=injector)

        self._builder.add_node(NODE_CONTEXT_INJECTION, context_node)

        # 2. Debater Agent Nodes
        if self._is_async:
            self._builder.add_node(
                NODE_COST_OPTIMIST,
                create_async_debater_node(AgentRole.COST_OPTIMIST, client),
            )
            self._builder.add_node(
                NODE_SECURITY_PARANOID,
                create_async_debater_node(AgentRole.SECURITY_PARANOID, client),
            )
            self._builder.add_node(
                NODE_SCALABILITY_REALIST,
                create_async_debater_node(AgentRole.SCALABILITY_REALIST, client),
            )
        else:
            self._builder.add_node(
                NODE_COST_OPTIMIST,
                create_debater_node(AgentRole.COST_OPTIMIST, client),
            )
            self._builder.add_node(
                NODE_SECURITY_PARANOID,
                create_debater_node(AgentRole.SECURITY_PARANOID, client),
            )
            self._builder.add_node(
                NODE_SCALABILITY_REALIST,
                create_debater_node(AgentRole.SCALABILITY_REALIST, client),
            )

        return self

    def wire_parallel_topology(self) -> DebateGraphBuilder:
        """
        Wire graph for parallel debater execution.

        Topology:
          START -> context_injection
          context_injection -> cost_optimist       (fan-out)
          context_injection -> security_paranoid   (fan-out)
          context_injection -> scalability_realist (fan-out)
          cost_optimist       -> END               (fan-in)
          security_paranoid   -> END               (fan-in)
          scalability_realist -> END               (fan-in)
        """
        self._builder.add_edge(START, NODE_CONTEXT_INJECTION)

        for node_name in ALL_DEBATER_NODES:
            self._builder.add_edge(NODE_CONTEXT_INJECTION, node_name)
            self._builder.add_edge(node_name, END)

        return self

    def wire_sequential_topology(self) -> DebateGraphBuilder:
        """
        Wire graph for sequential pipeline execution.

        Topology:
          START -> context_injection -> cost_optimist
          -> security_paranoid -> scalability_realist -> END
        """
        self._builder.add_edge(START, NODE_CONTEXT_INJECTION)
        self._builder.add_edge(NODE_CONTEXT_INJECTION, NODE_COST_OPTIMIST)
        self._builder.add_edge(NODE_COST_OPTIMIST, NODE_SECURITY_PARANOID)
        self._builder.add_edge(NODE_SECURITY_PARANOID, NODE_SCALABILITY_REALIST)
        self._builder.add_edge(NODE_SCALABILITY_REALIST, END)

        return self

    def compile(self) -> object:
        """
        Compile the StateGraph into an executable LangGraph runtime.

        Returns:
            Compiled StateGraph runtime instance.
        """
        return self._builder.compile()


def create_debate_graph(
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    is_async: bool = False,
) -> object:
    """
    Factory function to construct and compile the debate graph.

    Args:
        mode: Execution topology — "parallel" (default) or "sequential".
        llm_client: Optional Groq client instance.
        injector: Optional ContextInjector instance.
        is_async: If True, uses async node handlers.

    Returns:
        CompiledStateGraph ready for invocation.
    """
    builder = DebateGraphBuilder(
        llm_client=llm_client,
        injector=injector,
        is_async=is_async,
    )
    builder.register_nodes()

    if mode == "sequential":
        builder.wire_sequential_topology()
    else:
        builder.wire_parallel_topology()

    return builder.compile()


def run_debate_graph(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
) -> DebateState:
    """
    Synchronously execute a debate graph turn.

    Args:
        initial_state: Initialized DebateState.
        mode: "parallel" or "sequential".
        llm_client: Optional Groq client.
        injector: Optional ContextInjector.

    Returns:
        Updated DebateState containing new transcript entries and RAG context.
    """
    graph: Any = create_debate_graph(
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        is_async=False,
    )
    raw_result: Any = graph.invoke(initial_state)
    return cast(DebateState, raw_result)


async def run_debate_graph_async(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
) -> DebateState:
    """
    Asynchronously execute a debate graph turn.

    Args:
        initial_state: Initialized DebateState.
        mode: "parallel" or "sequential".
        llm_client: Optional Groq client.
        injector: Optional ContextInjector.

    Returns:
        Updated DebateState containing new transcript entries and RAG context.
    """
    graph: Any = create_debate_graph(
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        is_async=True,
    )
    raw_result: Any = await graph.ainvoke(initial_state)
    return cast(DebateState, raw_result)
