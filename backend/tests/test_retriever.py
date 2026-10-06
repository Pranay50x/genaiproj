"""
tests/test_retriever.py

Unit tests for the VectorDB retriever (Phase 4).

Tests cover:
  - Basic semantic search (query → results)
  - Empty query handling
  - Top-K parameter control
  - Metadata filtering (by corpus, tags, document title)
  - Result structure and fields
  - Query by pre-computed embedding
  - Empty collection behavior
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest

from core.vectordb.chroma_client import ChromaClientManager
from core.vectordb.loader import VectorDBLoader
from core.vectordb.retriever import RetrievalResult, RetrieverConfig, VectorDBRetriever

if TYPE_CHECKING:
    from core.ingestion.embedder import EmbeddingResult


@pytest.fixture()
def loaded_retriever(
    chroma_manager: ChromaClientManager,
    sample_embedding_results: list[EmbeddingResult],
) -> VectorDBRetriever:
    """Create a retriever with sample data loaded into ChromaDB."""
    from core.ingestion.embedder import SentenceTransformerEmbedder

    # Load sample data
    loader = VectorDBLoader(chroma_manager=chroma_manager)
    loader.load_embeddings(sample_embedding_results)

    # Create retriever with same embedder and manager
    embedder = SentenceTransformerEmbedder()
    retriever = VectorDBRetriever(
        chroma_manager=chroma_manager,
        embedder=embedder,
    )
    return retriever


class TestRetrieverConfig:
    """Tests for RetrieverConfig validation."""

    def test_default_config(self) -> None:
        """Default config should have sensible defaults."""
        config = RetrieverConfig()
        assert config.top_k == 5
        assert config.include_distances is True
        assert config.include_documents is True
        assert config.include_metadatas is True

    def test_custom_top_k(self) -> None:
        """Custom top_k should be accepted within range."""
        config = RetrieverConfig(top_k=10)
        assert config.top_k == 10

    def test_top_k_min_bound(self) -> None:
        """top_k must be >= 1."""
        with pytest.raises(Exception):
            RetrieverConfig(top_k=0)

    def test_top_k_max_bound(self) -> None:
        """top_k must be <= 50."""
        with pytest.raises(Exception):
            RetrieverConfig(top_k=51)

    def test_config_is_frozen(self) -> None:
        """Config should be immutable."""
        config = RetrieverConfig()
        with pytest.raises(Exception):
            config.top_k = 10  # type: ignore[misc]


class TestVectorDBRetriever:
    """Tests for VectorDBRetriever with ephemeral ChromaDB."""

    def test_basic_query(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Should return results for a basic text query."""
        results = loaded_retriever.query("architecture pattern")
        assert isinstance(results, list)
        assert len(results) > 0
        assert all(isinstance(r, RetrievalResult) for r in results)

    def test_empty_query_returns_empty(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Empty query should return empty results."""
        results = loaded_retriever.query("")
        assert results == []

    def test_whitespace_query_returns_empty(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Whitespace-only query should return empty results."""
        results = loaded_retriever.query("   ")
        assert results == []

    def test_top_k_controls_result_count(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """top_k should limit the number of results."""
        results = loaded_retriever.query("architecture", top_k=3)
        assert len(results) <= 3

    def test_top_k_1(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """top_k=1 should return exactly 1 result."""
        results = loaded_retriever.query("architecture", top_k=1)
        assert len(results) == 1

    def test_result_has_required_fields(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Each result should have all required fields populated."""
        results = loaded_retriever.query("architecture", top_k=1)
        assert len(results) > 0
        result = results[0]

        assert result.document_id != ""
        assert result.text != ""
        assert isinstance(result.distance, float)
        assert result.source_corpus != ""
        assert result.source_document_title != ""

    def test_results_have_distances(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Results should include distance scores."""
        results = loaded_retriever.query("architecture")
        for result in results:
            assert isinstance(result.distance, float)

    def test_filter_by_corpus(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Filtering by corpus should only return matching documents."""
        results = loaded_retriever.query(
            "architecture",
            filter_corpus="aws_well_architected",
        )
        for result in results:
            assert result.source_corpus == "aws_well_architected"

    def test_filter_by_corpus_no_match(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Filtering by non-existent corpus should return empty."""
        results = loaded_retriever.query(
            "architecture",
            filter_corpus="nonexistent_corpus",
        )
        assert results == []

    def test_query_empty_collection(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Querying an empty collection should return empty results."""
        from core.ingestion.embedder import SentenceTransformerEmbedder

        retriever = VectorDBRetriever(
            chroma_manager=chroma_manager,
            embedder=SentenceTransformerEmbedder(),
        )
        results = retriever.query("anything")
        assert results == []

    def test_query_by_embedding(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Should support querying with a pre-computed embedding vector."""
        # Get an embedding from the embedder
        query_emb = loaded_retriever.embedder.embed_single("architecture")
        results = loaded_retriever.query_by_embedding(query_emb, top_k=3)
        assert isinstance(results, list)
        assert len(results) <= 3

    def test_manager_property(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Manager property should return the ChromaClientManager."""
        assert loaded_retriever.manager is not None

    def test_embedder_property(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Embedder property should return the SentenceTransformerEmbedder."""
        assert loaded_retriever.embedder is not None

    def test_config_property(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Config property should return the RetrieverConfig."""
        assert isinstance(loaded_retriever.config, RetrieverConfig)

    def test_tags_parsed_correctly(
        self, loaded_retriever: VectorDBRetriever
    ) -> None:
        """Tags should be parsed from comma-separated strings back to lists."""
        results = loaded_retriever.query("architecture", top_k=1)
        if results:
            assert isinstance(results[0].tags, list)
