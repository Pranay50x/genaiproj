"""
tests/test_loader.py

Unit tests for the VectorDB data loader (Phase 4).

Tests cover:
  - Document ID generation and sanitization
  - Loading embeddings into ChromaDB
  - Idempotent upserts (re-running doesn't duplicate)
  - Batch processing
  - Clear-before-load behavior
  - Loading from IngestionResult
  - LoaderResult statistics
"""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from pydantic import ValidationError

from core.vectordb.loader import (
    LoaderConfig,
    LoaderResult,
    VectorDBLoader,
    _make_document_id,  # pyright: ignore[reportPrivateUsage]
    _sanitize_id,  # pyright: ignore[reportPrivateUsage]
)

if TYPE_CHECKING:
    from core.ingestion.embedder import EmbeddingResult
    from core.vectordb.chroma_client import ChromaClientManager


class TestSanitizeId:
    """Tests for the _sanitize_id helper."""

    def test_basic_sanitization(self) -> None:
        """Special characters should be replaced with underscores."""
        result = _sanitize_id("hello world!")
        # The `!` becomes `_`, then trailing `_` is stripped
        assert result == "hello_world"
        result2 = _sanitize_id("hello world")
        assert " " not in result2

    def test_collapses_multiple_underscores(self) -> None:
        """Consecutive underscores should be collapsed."""
        result = _sanitize_id("a___b")
        assert result == "a_b"

    def test_strips_leading_trailing_underscores(self) -> None:
        """Leading/trailing underscores should be stripped."""
        result = _sanitize_id("__hello__")
        assert result == "hello"

    def test_long_ids_are_truncated(self) -> None:
        """IDs longer than 128 chars should be truncated with hash suffix."""
        long_input = "a" * 200
        result = _sanitize_id(long_input)
        assert len(result) <= 128

    def test_preserves_safe_characters(self) -> None:
        """Alphanumeric, hyphens, and underscores should be preserved."""
        result = _sanitize_id("hello-world_123")
        assert result == "hello-world_123"


class TestMakeDocumentId:
    """Tests for the _make_document_id helper."""

    def test_deterministic_ids(self, sample_embedding_results: list[EmbeddingResult]) -> None:
        """Same embedding should always produce the same ID."""
        emb = sample_embedding_results[0]
        id1 = _make_document_id(emb)
        id2 = _make_document_id(emb)
        assert id1 == id2

    def test_different_embeddings_different_ids(
        self, sample_embedding_results: list[EmbeddingResult]
    ) -> None:
        """Different embeddings should produce different IDs."""
        id1 = _make_document_id(sample_embedding_results[0])
        id2 = _make_document_id(sample_embedding_results[1])
        assert id1 != id2

    def test_id_contains_corpus_info(self, sample_embedding_results: list[EmbeddingResult]) -> None:
        """Document ID should contain corpus source info."""
        emb = sample_embedding_results[0]
        doc_id = _make_document_id(emb)
        assert "aws_well_architected" in doc_id or "system_design_patterns" in doc_id


class TestLoaderConfig:
    """Tests for LoaderConfig validation."""

    def test_default_config(self) -> None:
        """Default config should have sensible defaults."""
        config = LoaderConfig()
        assert config.batch_size == 100
        assert config.clear_before_load is False

    def test_custom_batch_size(self) -> None:
        """Custom batch size should be accepted."""
        config = LoaderConfig(batch_size=50)
        assert config.batch_size == 50

    def test_config_is_frozen(self) -> None:
        """Config should be immutable."""
        config = LoaderConfig()
        with pytest.raises(ValidationError):
            config.batch_size = 200  # type: ignore[misc]


class TestVectorDBLoader:
    """Tests for VectorDBLoader with ephemeral ChromaDB."""

    def test_load_embeddings(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """Should load embeddings into ChromaDB successfully."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        result = loader.load_embeddings(sample_embedding_results)

        assert isinstance(result, LoaderResult)
        assert result.total_loaded == len(sample_embedding_results)
        assert result.collection_count == len(sample_embedding_results)
        assert result.was_cleared is False

    def test_upsert_idempotency(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """Loading the same embeddings twice should not duplicate documents."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        loader.load_embeddings(sample_embedding_results)
        result = loader.load_embeddings(sample_embedding_results)

        # Count should remain the same (upsert, not insert)
        assert result.collection_count == len(sample_embedding_results)

    def test_clear_before_load(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """clear_before_load should delete and recreate the collection."""
        loader = VectorDBLoader(
            chroma_manager=chroma_manager,
            loader_config=LoaderConfig(clear_before_load=True),
        )
        result = loader.load_embeddings(sample_embedding_results)

        assert result.was_cleared is True
        assert result.collection_count == len(sample_embedding_results)

    def test_batch_processing(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """Small batch size should still load all documents."""
        loader = VectorDBLoader(
            chroma_manager=chroma_manager,
            loader_config=LoaderConfig(batch_size=3),
        )
        result = loader.load_embeddings(sample_embedding_results)
        assert result.total_loaded == len(sample_embedding_results)

    def test_empty_embeddings(
        self,
        chroma_manager: ChromaClientManager,
    ) -> None:
        """Loading empty list should succeed with 0 documents."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        result = loader.load_embeddings([])
        assert result.total_loaded == 0
        assert result.collection_count == 0

    def test_metadata_preserved(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """Loaded documents should preserve metadata."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        loader.load_embeddings(sample_embedding_results)

        collection = chroma_manager.get_or_create_collection()
        result = collection.get(limit=1, include=["metadatas"])

        assert result["metadatas"] is not None
        assert len(result["metadatas"]) > 0
        metadata = result["metadatas"][0]
        assert "source_corpus" in metadata
        assert "source_document_title" in metadata
        assert "source_section" in metadata

    def test_loader_result_fields(
        self,
        chroma_manager: ChromaClientManager,
        sample_embedding_results: list[EmbeddingResult],
    ) -> None:
        """LoaderResult should contain all expected fields."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        result = loader.load_embeddings(sample_embedding_results)

        assert result.collection_name == chroma_manager.config.collection_name
        assert result.total_loaded > 0
        assert result.collection_count > 0

    def test_manager_property(
        self,
        chroma_manager: ChromaClientManager,
    ) -> None:
        """Manager property should return the configured ChromaClientManager."""
        loader = VectorDBLoader(chroma_manager=chroma_manager)
        assert loader.manager is chroma_manager

    def test_config_property(self) -> None:
        """Config property should return the configured LoaderConfig."""
        config = LoaderConfig(batch_size=42)
        loader = VectorDBLoader(loader_config=config)
        assert loader.config.batch_size == 42
