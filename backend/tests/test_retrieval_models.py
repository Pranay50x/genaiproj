"""
tests/test_retrieval_models.py

Unit tests for retrieval Pydantic models (Phase 4).

Tests cover:
  - RetrievalRequest validation (query, top_k, filters)
  - RetrievalResponse structure
  - RetrievedSnippet fields
  - CollectionStatusResponse
  - IngestionTriggerResponse
  - Edge cases and constraint violations
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.retrieval import (
    CollectionStatusResponse,
    IngestionTriggerResponse,
    RetrievalRequest,
    RetrievalResponse,
    RetrievedSnippet,
)


class TestRetrievalRequest:
    """Tests for the RetrievalRequest schema."""

    def test_valid_request(self) -> None:
        """Valid request with all fields."""
        req = RetrievalRequest(
            query="circuit breaker pattern",
            top_k=10,
            filter_corpus="aws_well_architected",
            filter_tags=["reliability", "availability"],
            filter_document_title="AWS WAF — Reliability Pillar",
        )
        assert req.query == "circuit breaker pattern"
        assert req.top_k == 10
        assert req.filter_corpus == "aws_well_architected"
        assert req.filter_tags == ["reliability", "availability"]

    def test_minimal_request(self) -> None:
        """Minimal request with only required fields."""
        req = RetrievalRequest(query="test")
        assert req.query == "test"
        assert req.top_k == 5  # default
        assert req.filter_corpus is None
        assert req.filter_tags is None
        assert req.filter_document_title is None

    def test_empty_query_rejected(self) -> None:
        """Empty query should be rejected (min_length=1)."""
        with pytest.raises(ValidationError):
            RetrievalRequest(query="")

    def test_top_k_zero_rejected(self) -> None:
        """top_k=0 should be rejected (ge=1)."""
        with pytest.raises(ValidationError):
            RetrievalRequest(query="test", top_k=0)

    def test_top_k_over_max_rejected(self) -> None:
        """top_k > 50 should be rejected (le=50)."""
        with pytest.raises(ValidationError):
            RetrievalRequest(query="test", top_k=51)

    def test_extra_fields_rejected(self) -> None:
        """Unknown fields should be rejected."""
        with pytest.raises(ValidationError):
            RetrievalRequest(query="test", unknown="value")  # type: ignore[call-arg]


class TestRetrievedSnippet:
    """Tests for the RetrievedSnippet schema."""

    def test_valid_snippet(self) -> None:
        """Valid snippet with all fields."""
        snippet = RetrievedSnippet(
            rank=1,
            text="Circuit breakers prevent cascading failures...",
            distance=0.15,
            source_corpus="system_design_patterns",
            source_document_title="Circuit Breaker Pattern",
            source_section="Overview",
            chunk_index=0,
            tags=["patterns", "reliability"],
        )
        assert snippet.rank == 1
        assert snippet.distance == 0.15
        assert snippet.source_corpus == "system_design_patterns"
        assert "patterns" in snippet.tags

    def test_rank_zero_rejected(self) -> None:
        """rank must be >= 1."""
        with pytest.raises(ValidationError):
            RetrievedSnippet(
                rank=0,
                text="test",
                distance=0.1,
                source_corpus="test",
                source_document_title="test",
                source_section="test",
                chunk_index=0,
            )

    def test_negative_chunk_index_rejected(self) -> None:
        """chunk_index must be >= 0."""
        with pytest.raises(ValidationError):
            RetrievedSnippet(
                rank=1,
                text="test",
                distance=0.1,
                source_corpus="test",
                source_document_title="test",
                source_section="test",
                chunk_index=-1,
            )


class TestRetrievalResponse:
    """Tests for the RetrievalResponse schema."""

    def test_valid_response(self) -> None:
        """Valid response with results."""
        snippet = RetrievedSnippet(
            rank=1,
            text="Some text",
            distance=0.2,
            source_corpus="test",
            source_document_title="Doc",
            source_section="Sec",
            chunk_index=0,
        )
        response = RetrievalResponse(
            query="test query",
            total_results=1,
            results=[snippet],
        )
        assert response.query == "test query"
        assert response.total_results == 1
        assert len(response.results) == 1

    def test_empty_results(self) -> None:
        """Response with zero results."""
        response = RetrievalResponse(
            query="no results",
            total_results=0,
            results=[],
        )
        assert response.total_results == 0
        assert response.results == []


class TestCollectionStatusResponse:
    """Tests for the CollectionStatusResponse schema."""

    def test_ready_status(self) -> None:
        """Collection with documents should be 'ready'."""
        response = CollectionStatusResponse(
            collection_name="test_collection",
            document_count=100,
            status="ready",
        )
        assert response.status == "ready"
        assert response.document_count == 100

    def test_empty_status(self) -> None:
        """Empty collection should be 'empty'."""
        response = CollectionStatusResponse(
            collection_name="test_collection",
            document_count=0,
            status="empty",
        )
        assert response.status == "empty"
        assert response.document_count == 0


class TestIngestionTriggerResponse:
    """Tests for the IngestionTriggerResponse schema."""

    def test_valid_response(self) -> None:
        """Valid ingestion trigger response."""
        response = IngestionTriggerResponse(
            total_documents_processed=26,
            total_chunks_created=150,
            total_embeddings_loaded=150,
            collection_name="mace_engineering_corpus",
            collection_count=150,
        )
        assert response.total_documents_processed == 26
        assert response.total_chunks_created == 150
        assert response.total_embeddings_loaded == 150
