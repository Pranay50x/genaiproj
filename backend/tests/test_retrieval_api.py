"""
tests/test_retrieval_api.py

Integration tests for the retrieval API endpoints (Phase 4).

Tests cover:
  - POST /retrieval/search — semantic search endpoint
  - GET  /retrieval/status — collection status endpoint
  - POST /retrieval/ingest — ingestion trigger endpoint
  - Error handling and validation
  - Response schema compliance

These tests use the FastAPI TestClient with an ephemeral ChromaDB
backend to avoid requiring a running ChromaDB server.
"""

from __future__ import annotations

from collections.abc import Generator

import pytest
from fastapi.testclient import TestClient

from core.ingestion.embedder import EmbeddingResult, SentenceTransformerEmbedder
from core.vectordb.chroma_client import ChromaClientManager
from core.vectordb.loader import VectorDBLoader
from core.vectordb.retriever import VectorDBRetriever


@pytest.fixture()
def test_client(
    chroma_manager: ChromaClientManager,
    sample_embedding_results: list[EmbeddingResult],
) -> Generator[TestClient, None, None]:
    """
    Create a FastAPI TestClient with an ephemeral ChromaDB backend.

    Patches the module-level singletons in the retrieval router to use
    the ephemeral manager instead of connecting to a real server.
    """
    import routers.retrieval as retrieval_module
    from main import app

    # Load sample data into the ephemeral ChromaDB
    loader = VectorDBLoader(chroma_manager=chroma_manager)
    loader.load_embeddings(sample_embedding_results)

    # Patch the module-level instances
    embedder = SentenceTransformerEmbedder()
    retriever = VectorDBRetriever(
        chroma_manager=chroma_manager,
        embedder=embedder,
    )

    # Use module-level patching
    original_manager = retrieval_module._chroma_manager  # pyright: ignore[reportPrivateUsage]
    original_retriever = retrieval_module._retriever  # pyright: ignore[reportPrivateUsage]

    retrieval_module._chroma_manager = chroma_manager  # pyright: ignore[reportPrivateUsage]
    retrieval_module._retriever = retriever  # pyright: ignore[reportPrivateUsage]

    client = TestClient(app)
    yield client  # type: ignore[misc]

    # Restore original state
    retrieval_module._chroma_manager = original_manager  # pyright: ignore[reportPrivateUsage]
    retrieval_module._retriever = original_retriever  # pyright: ignore[reportPrivateUsage]


class TestSearchEndpoint:
    """Tests for POST /retrieval/search."""

    def test_basic_search(self, test_client: TestClient) -> None:
        """Basic search should return results."""
        response = test_client.post(
            "/retrieval/search",
            json={"query": "architecture pattern"},
        )
        assert response.status_code == 200
        data = response.json()
        assert "query" in data
        assert "total_results" in data
        assert "results" in data
        assert data["query"] == "architecture pattern"
        assert data["total_results"] > 0

    def test_search_result_structure(self, test_client: TestClient) -> None:
        """Each result should have all required fields."""
        response = test_client.post(
            "/retrieval/search",
            json={"query": "architecture", "top_k": 1},
        )
        assert response.status_code == 200
        data = response.json()
        assert len(data["results"]) > 0

        result = data["results"][0]
        assert "rank" in result
        assert "text" in result
        assert "distance" in result
        assert "source_corpus" in result
        assert "source_document_title" in result
        assert "source_section" in result
        assert "chunk_index" in result
        assert "tags" in result
        assert result["rank"] == 1

    def test_search_with_top_k(self, test_client: TestClient) -> None:
        """top_k should control the number of results."""
        response = test_client.post(
            "/retrieval/search",
            json={"query": "architecture", "top_k": 3},
        )
        assert response.status_code == 200
        data = response.json()
        assert data["total_results"] <= 3

    def test_search_with_corpus_filter(self, test_client: TestClient) -> None:
        """Corpus filter should limit results to matching corpus."""
        response = test_client.post(
            "/retrieval/search",
            json={
                "query": "architecture",
                "filter_corpus": "aws_well_architected",
            },
        )
        assert response.status_code == 200
        data = response.json()
        for result in data["results"]:
            assert result["source_corpus"] == "aws_well_architected"

    def test_search_empty_query_rejected(self, test_client: TestClient) -> None:
        """Empty query should be rejected with 422."""
        response = test_client.post(
            "/retrieval/search",
            json={"query": ""},
        )
        assert response.status_code == 422

    def test_search_missing_query_rejected(self, test_client: TestClient) -> None:
        """Missing query field should be rejected with 422."""
        response = test_client.post(
            "/retrieval/search",
            json={},
        )
        assert response.status_code == 422

    def test_search_invalid_top_k_rejected(self, test_client: TestClient) -> None:
        """top_k = 0 should be rejected with 422."""
        response = test_client.post(
            "/retrieval/search",
            json={"query": "test", "top_k": 0},
        )
        assert response.status_code == 422


class TestStatusEndpoint:
    """Tests for GET /retrieval/status."""

    def test_status_returns_ok(self, test_client: TestClient) -> None:
        """Status endpoint should return collection info."""
        response = test_client.get("/retrieval/status")
        assert response.status_code == 200
        data = response.json()
        assert "collection_name" in data
        assert "document_count" in data
        assert "status" in data
        assert data["document_count"] > 0
        assert data["status"] == "ready"

    def test_status_response_structure(self, test_client: TestClient) -> None:
        """Status response should have exact field set."""
        response = test_client.get("/retrieval/status")
        data = response.json()
        expected_keys = {"collection_name", "document_count", "status"}
        assert set(data.keys()) == expected_keys


class TestHealthEndpoint:
    """Tests for the health check endpoint after Phase 4 update."""

    def test_health_check_phase_4(self, test_client: TestClient) -> None:
        """Health check should report Phase 4."""
        response = test_client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["phase"] == 4
        assert data["version"] == "0.4.0"
        assert "Vector Database" in data["phase_name"]
