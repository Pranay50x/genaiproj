"""
tests/test_context_injection.py

Unit tests for Phase 7 ChromaDB RAG context injection into LangGraph debate state.
"""

from __future__ import annotations

from typing import cast
from unittest.mock import MagicMock

from core.agents.base_persona import get_persona_config_by_role
from core.graphs.context_injection import (
    ContextInjector,
    build_persona_rag_queries,
    convert_retrieval_result_to_context,
    extract_architecture_keywords,
    rag_context_node,
)
from core.vectordb.retriever import RetrievalResult, VectorDBRetriever
from models.graph_state import DebateState, RetrievedContext

# ---------------------------------------------------------------------------
# Test extract_architecture_keywords
# ---------------------------------------------------------------------------


def test_extract_keywords_from_parsed_graph() -> None:
    """Test extracting components from serialized architecture_graph in state."""
    state: DebateState = {
        "architecture_graph": {
            "nodes": [
                {"id": "api-gw", "label": "API Gateway", "node_type": "load-balancer"},
                {"id": "auth-svc", "label": "Auth Service", "node_type": "service"},
                {"id": "db", "label": "PostgreSQL", "node_type": "database"},
            ],
            "edges": [],
        }
    }
    keywords = extract_architecture_keywords(state)
    assert "api-gw" in keywords
    assert "API Gateway" in keywords
    assert "PostgreSQL" in keywords
    assert "database" in keywords


def test_extract_keywords_from_mermaid_text() -> None:
    """Test extracting components from Mermaid declarative diagram string."""
    state: DebateState = {
        "input_description": (
            "graph TD\n"
            "  client[Client] --> gateway[API Gateway]\n"
            "  gateway --> orders[Order Service]\n"
            "  orders --> redis[(Redis Cache)]\n"
        )
    }
    keywords = extract_architecture_keywords(state)
    assert "client" in keywords
    assert "gateway" in keywords
    assert "orders" in keywords
    assert "redis" in keywords


def test_extract_keywords_fallback() -> None:
    """Test default fallback when state has empty description and graph."""
    state: DebateState = {}
    keywords = extract_architecture_keywords(state)
    assert len(keywords) >= 1
    assert "api-gateway" in keywords


# ---------------------------------------------------------------------------
# Test build_persona_rag_queries
# ---------------------------------------------------------------------------


def test_build_cost_optimist_queries() -> None:
    """Test query generation using Cost-Optimist hints."""
    config = get_persona_config_by_role("cost_optimist")
    components = ["aurora-db", "fargate-worker"]
    queries = build_persona_rag_queries(config, components)

    assert len(queries) >= 1
    # Check component substitution
    assert any("aurora-db" in q for q in queries)


def test_build_security_paranoid_queries() -> None:
    """Test query generation using Security-Paranoid hints."""
    config = get_persona_config_by_role("security_paranoid")
    components = ["api-gateway"]
    queries = build_persona_rag_queries(config, components)

    assert len(queries) >= 1
    assert any("api-gateway" in q for q in queries)


# ---------------------------------------------------------------------------
# Test convert_retrieval_result_to_context
# ---------------------------------------------------------------------------


def test_convert_retrieval_result_normalization() -> None:
    """Test distance-to-similarity conversion and document source formatting."""
    res = RetrievalResult(
        document_id="doc-123",
        text="Deploy Redis cluster in multi-AZ configuration.",
        distance=0.4,
        source_corpus="aws_well_architected",
        source_document_title="Reliability Pillar",
        source_section="Fault Tolerance",
        chunk_index=2,
    )
    context = convert_retrieval_result_to_context(res)
    assert isinstance(context, RetrievedContext)
    assert context.chunk_text == res.text
    assert "Reliability Pillar (Fault Tolerance)" in context.source_document
    # Cosine distance 0.4 -> 1.0 - (0.4 / 2.0) = 0.8
    assert 0.79 <= context.relevance_score <= 0.81


# ---------------------------------------------------------------------------
# Test ContextInjector
# ---------------------------------------------------------------------------


def test_context_injector_with_mock_retriever() -> None:
    """Test ContextInjector querying vector DB and deduplicating results."""
    mock_retriever = MagicMock(spec=VectorDBRetriever)
    mock_retriever.query.return_value = [
        RetrievalResult(
            document_id="doc-1",
            text="Use exponential backoff with jitter on network timeouts.",
            distance=0.3,
            source_document_title="Reliability Guide",
        ),
        RetrievalResult(
            document_id="doc-2",
            text="Use exponential backoff with jitter on network timeouts.",  # duplicate text
            distance=0.35,
            source_document_title="Reliability Guide Copy",
        ),
    ]

    injector = ContextInjector(retriever=mock_retriever)
    state: DebateState = {
        "input_description": "API Gateway talking to payment service",
        "active_agents": ["cost_optimist", "scalability_realist"],
    }
    injected = injector.inject_context_for_state(state)

    assert len(injected) >= 1
    # Verify deduplication
    assert len(injected) == 1
    assert "exponential backoff" in str(injected[0]["chunk_text"])


def test_context_injector_synthetic_fallback() -> None:
    """Test synthetic fallback when retriever raises an error or finds 0 items."""
    mock_retriever = MagicMock(spec=VectorDBRetriever)
    mock_retriever.query.side_effect = ConnectionError("Chroma down")

    injector = ContextInjector(retriever=mock_retriever)
    state: DebateState = {"input_description": "Web app with Postgres"}
    injected = injector.inject_context_for_state(state)

    assert len(injected) == 3
    doc_titles = [str(item["source_document"]) for item in injected]
    assert any("Reliability" in t for t in doc_titles)
    assert any("Cost Optimization" in t for t in doc_titles)
    assert any("Security" in t for t in doc_titles)


# ---------------------------------------------------------------------------
# Test rag_context_node
# ---------------------------------------------------------------------------


def test_rag_context_node_execution() -> None:
    """Test rag_context_node execution updating state rag_context field."""
    mock_retriever = MagicMock(spec=VectorDBRetriever)
    mock_retriever.query.return_value = [
        RetrievalResult(
            document_id="snippet-1",
            text="Implement rate limiting at the API gateway layer.",
            distance=0.2,
            source_document_title="Security Patterns",
        )
    ]
    injector = ContextInjector(retriever=mock_retriever)

    state: DebateState = {
        "input_description": "API Gateway with microservices",
        "active_agents": ["security_paranoid"],
    }

    result = rag_context_node(state, injector=injector)
    assert "rag_context" in result
    rag_items = cast(list[dict[str, object]], result["rag_context"])
    assert len(rag_items) >= 1
    assert "rate limiting" in str(rag_items[0].get("chunk_text", ""))
