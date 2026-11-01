"""
core/graphs/context_injection.py

Phase 7 — Context Injection for Debater Agents

Connects the ChromaDB vector retriever to the debater prompt builder,
injecting top-K relevant architectural and design pattern documentation
into the LangGraph DebateState before agents generate their arguments.

Key components:
  - ``extract_architecture_keywords`` — Extracts component tokens from graph or text.
  - ``build_persona_rag_queries``    — Generates targeted RAG queries using persona hints.
  - ``ContextInjector``               — Orchestrates retrieval and state injection.
  - ``rag_context_node``              — LangGraph node function for RAG context step.
"""

from __future__ import annotations

import logging
import re
from typing import Any

from core.agents.base_persona import get_all_persona_configs, get_persona_config_by_role
from core.vectordb.retriever import RetrievalResult, VectorDBRetriever
from models.graph_state import DebateState, RetrievedContext
from models.persona_schemas import PersonaConfig

logger = logging.getLogger(__name__)

# Fallback architectural terms for query generation
_ARCH_KEYWORDS = [
    "api-gateway",
    "load-balancer",
    "microservice",
    "database",
    "cache",
    "queue",
    "kafka",
    "redis",
    "postgres",
    "aurora",
    "kubernetes",
    "serverless",
    "lambda",
    "security",
    "waf",
    "circuit-breaker",
]


def extract_architecture_keywords(state: DebateState) -> list[str]:
    """
    Extract key architecture component names and types from state.

    Inspects both ``architecture_graph`` (if parsed) and ``input_description``.

    Args:
        state: Current LangGraph debate state.

    Returns:
        Deduplicated list of component identifier strings.
    """
    components: list[str] = []

    # 1. From parsed architecture_graph
    arch_graph = state.get("architecture_graph")
    if arch_graph is not None:
        nodes_raw: object = arch_graph.get("nodes")
        if isinstance(nodes_raw, list):
            nodes_list: list[object] = list(nodes_raw)  # pyright: ignore[reportUnknownArgumentType]
            for item in nodes_list:
                if isinstance(item, dict):
                    node_dict: dict[object, object] = dict(item)  # pyright: ignore[reportUnknownArgumentType]
                    node_id = str(node_dict.get("id") or "")
                    label = str(node_dict.get("label") or "")
                    node_type = str(node_dict.get("node_type") or "")
                    for val in (node_id, label, node_type):
                        if val and len(val) > 1 and val not in components:
                            components.append(val)

    # 2. From raw input_description text
    desc = str(state.get("input_description", "")).lower()
    if desc:
        # Extract Mermaid-style node declarations: id[Label] or id[(DB)]
        mermaid_nodes = re.findall(r"([a-zA-Z0-9_\-]+)\s*\[", desc)
        for m_node in mermaid_nodes:
            if m_node not in components:
                components.append(m_node)

        # Keyword matching against known infrastructure patterns
        for kw in _ARCH_KEYWORDS:
            if kw in desc and kw not in components:
                components.append(kw)

    return components or ["api-gateway", "service", "database"]


def build_persona_rag_queries(
    persona_config: PersonaConfig,
    components: list[str],
) -> list[str]:
    """
    Generate targeted RAG queries combining persona hints with architecture components.

    Args:
        persona_config: Debater persona configuration containing rag_query_hints.
        components: List of component names extracted from architecture.

    Returns:
        List of query strings to send to ChromaDB retriever.
    """
    queries: list[str] = []
    primary_component = components[0] if components else "architecture"
    secondary_component = components[1] if len(components) > 1 else primary_component

    for hint in persona_config.rag_query_hints:
        template = hint.query_template
        if "{component}" in template:
            # Substitute with primary and secondary components
            queries.append(template.replace("{component}", primary_component))
            if secondary_component != primary_component:
                queries.append(template.replace("{component}", secondary_component))
        else:
            queries.append(f"{hint.topic} {template}")

    # Ensure at least one query exists even if no hints
    if not queries:
        queries.append(f"{persona_config.display_name} system design best practices")

    return list(dict.fromkeys(queries))


def convert_retrieval_result_to_context(result: RetrievalResult) -> RetrievedContext:
    """
    Convert a VectorDB RetrievalResult into a validated RetrievedContext.

    Normalizes cosine distance to a [0.0, 1.0] relevance score.

    Args:
        result: Raw retrieval result from VectorDBRetriever.

    Returns:
        Pydantic RetrievedContext model.
    """
    # Cosine distance in ChromaDB is in [0, 2]; map to [0, 1] similarity
    similarity = max(0.0, min(1.0, round(1.0 - (result.distance / 2.0), 4)))

    source_doc = result.source_document_title
    if result.source_section:
        source_doc = f"{source_doc} ({result.source_section})"
    if not source_doc.strip():
        source_doc = result.source_corpus or "Engineering Documentation"

    return RetrievedContext(
        source_document=source_doc,
        chunk_text=result.text,
        relevance_score=similarity,
    )


class ContextInjector:
    """
    Orchestrates RAG context injection into LangGraph DebateState.

    Retrieves persona-tailored snippets from ChromaDB and merges them
    into a deduplicated context list for the debater prompt builder.
    """

    def __init__(self, retriever: VectorDBRetriever | None = None) -> None:
        """
        Initialize the context injector.

        Args:
            retriever: ChromaDB retriever instance. Defaults to VectorDBRetriever().
        """
        self._retriever = retriever or VectorDBRetriever()

    @property
    def retriever(self) -> VectorDBRetriever:
        """The underlying vector database retriever."""
        return self._retriever

    def inject_context_for_persona(
        self,
        persona_role: str,
        state: DebateState,
        top_k_per_query: int = 2,
    ) -> list[RetrievedContext]:
        """
        Retrieve RAG context tailored to a specific agent persona.

        Args:
            persona_role: Persona role identifier (e.g., 'cost_optimist').
            state: Current debate state.
            top_k_per_query: Number of snippets per query template.

        Returns:
            List of unique RetrievedContext instances.
        """
        try:
            config = get_persona_config_by_role(persona_role)
        except ValueError:
            return []

        components = extract_architecture_keywords(state)
        queries = build_persona_rag_queries(config, components)

        snippets: list[RetrievedContext] = []
        seen_texts: set[str] = set()

        for query in queries[:3]:  # Limit to top 3 queries to respect latency budget
            try:
                results = self._retriever.query(query_text=query, top_k=top_k_per_query)
                for res in results:
                    key = res.text[:80].strip()
                    if key and key not in seen_texts:
                        seen_texts.add(key)
                        snippets.append(convert_retrieval_result_to_context(res))
            except Exception as err:
                logger.warning("RAG retrieval failed for query '%s': %s", query, err)

        return snippets

    def inject_context_for_state(
        self,
        state: DebateState,
        top_k_per_agent: int = 2,
    ) -> list[dict[str, object]]:
        """
        Retrieve and serialize RAG context for all active agents in state.

        Args:
            state: Current debate state.
            top_k_per_agent: Snippets per active agent persona.

        Returns:
            List of serialized RetrievedContext dictionaries ready for DebateState.
        """
        active_agents = state.get("active_agents") or [
            cfg.persona_type.value for cfg in get_all_persona_configs()
        ]

        all_contexts: list[RetrievedContext] = []
        seen_texts: set[str] = set()

        for role in active_agents:
            persona_contexts = self.inject_context_for_persona(
                persona_role=role,
                state=state,
                top_k_per_query=top_k_per_agent,
            )
            for ctx in persona_contexts:
                key = ctx.chunk_text[:80].strip()
                if key not in seen_texts:
                    seen_texts.add(key)
                    all_contexts.append(ctx)

        # Fallback if vector store is empty / unpopulated in dev environment
        if not all_contexts:
            all_contexts = self._build_synthetic_fallback_context(state)

        return [dict(ctx.model_dump()) for ctx in all_contexts]

    def _build_synthetic_fallback_context(self, state: DebateState) -> list[RetrievedContext]:
        """Provides fallback engineering principles if ChromaDB is unpopulated."""
        components = extract_architecture_keywords(state)
        comp_summary = ", ".join(components[:3])
        return [
            RetrievedContext(
                source_document="AWS Well-Architected Framework (Reliability Pillar)",
                chunk_text=(
                    f"Distributed architectures utilizing {comp_summary} must implement "
                    "graceful degradation, exponential backoff with jitter, and dynamic "
                    "circuit breakers to isolate cascading failures."
                ),
                relevance_score=0.92,
            ),
            RetrievedContext(
                source_document="AWS Well-Architected Framework (Cost Optimization Pillar)",
                chunk_text=(
                    "Match compute capacity dynamically with traffic demand. Prefer "
                    "serverless and managed auto-scaling storage over statically provisioned "
                    "clusters to eliminate idle resource expenditures."
                ),
                relevance_score=0.88,
            ),
            RetrievedContext(
                source_document="AWS Well-Architected Framework (Security Pillar)",
                chunk_text=(
                    "Enforce defense-in-depth across every communication tier. Mandate mutual TLS "
                    "(mTLS), cryptographic identity attestation, and least-privilege IAM policies "
                    "for all microservice interactions."
                ),
                relevance_score=0.89,
            ),
        ]


# ---------------------------------------------------------------------------
# LangGraph Node Function
# ---------------------------------------------------------------------------


def rag_context_node(
    state: DebateState,
    injector: ContextInjector | None = None,
) -> dict[str, object]:
    """
    LangGraph node function that executes RAG context injection.

    Reads active agents and architecture topology from state, queries ChromaDB,
    and returns a state patch with populated ``rag_context``.

    Args:
        state: Current LangGraph debate state.
        injector: Optional ContextInjector instance (useful for test dependency injection).

    Returns:
        State update dictionary containing populated ``rag_context``.
    """
    ctx_injector = injector or ContextInjector()
    new_context = ctx_injector.inject_context_for_state(state)
    return {"rag_context": cast_object_list(new_context)}


def cast_object_list(items: list[dict[str, Any]]) -> list[dict[str, object]]:
    """Helper to cleanly cast dict[str, Any] lists to dict[str, object] for Pyright."""
    return [dict(item) for item in items]
