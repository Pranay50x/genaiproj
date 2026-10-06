"""
tests/test_chroma_client.py

Unit tests for the ChromaDB client manager (Phase 4).

Tests cover:
  - Configuration defaults and env var resolution
  - Ephemeral client initialization
  - Collection creation with HNSW parameters
  - Collection info retrieval
  - Idempotent get_or_create_collection
  - Collection deletion and reset
  - Heartbeat connectivity check
"""

from __future__ import annotations

import pytest

from core.vectordb.chroma_client import ChromaClientManager, ChromaConfig, CollectionInfo


class TestChromaConfig:
    """Tests for ChromaConfig defaults and validation."""

    def test_default_config_values(self) -> None:
        """Default config uses env vars or fallback values."""
        config = ChromaConfig(ephemeral=True)
        assert config.collection_name == "mace_engineering_corpus"
        assert config.embedding_dimension == 384
        assert config.hnsw_space == "cosine"
        assert config.hnsw_construction_ef == 200
        assert config.hnsw_search_ef == 150
        assert config.hnsw_m == 16
        assert config.ephemeral is True

    def test_custom_config(self) -> None:
        """Custom config overrides all fields."""
        config = ChromaConfig(
            host="custom-host",
            port=9999,
            collection_name="test_collection",
            embedding_dimension=768,
            hnsw_space="l2",
            hnsw_construction_ef=100,
            hnsw_search_ef=50,
            hnsw_m=32,
            ephemeral=False,
        )
        assert config.host == "custom-host"
        assert config.port == 9999
        assert config.collection_name == "test_collection"
        assert config.embedding_dimension == 768
        assert config.hnsw_space == "l2"
        assert config.hnsw_construction_ef == 100
        assert config.hnsw_search_ef == 50
        assert config.hnsw_m == 32

    def test_config_is_frozen(self) -> None:
        """Config should be immutable (frozen=True)."""
        config = ChromaConfig(ephemeral=True)
        with pytest.raises(Exception):
            config.collection_name = "modified"  # type: ignore[misc]

    def test_config_forbids_extra_fields(self) -> None:
        """Config should reject unknown fields."""
        with pytest.raises(Exception):
            ChromaConfig(ephemeral=True, unknown_field="value")  # type: ignore[call-arg]


class TestChromaClientManager:
    """Tests for ChromaClientManager with ephemeral backend."""

    def test_ephemeral_client_initialization(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Ephemeral client should initialize without errors."""
        client = chroma_manager.client
        assert client is not None

    def test_get_or_create_collection(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Should create a collection with HNSW parameters."""
        collection = chroma_manager.get_or_create_collection()
        assert collection is not None
        assert collection.name == chroma_manager.config.collection_name

    def test_collection_is_idempotent(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Multiple get_or_create calls should return the same collection."""
        c1 = chroma_manager.get_or_create_collection()
        c2 = chroma_manager.get_or_create_collection()
        assert c1.name == c2.name

    def test_collection_info_empty(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Collection info for a fresh collection should show 0 documents."""
        info = chroma_manager.collection_info()
        assert isinstance(info, CollectionInfo)
        assert info.name == chroma_manager.config.collection_name
        assert info.count == 0

    def test_collection_info_after_insert(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Collection info should reflect inserted document count."""
        collection = chroma_manager.get_or_create_collection()
        collection.add(
            ids=["test-1", "test-2"],
            documents=["doc one", "doc two"],
            embeddings=[[0.1] * 384, [0.2] * 384],
        )
        info = chroma_manager.collection_info()
        assert info.count == 2

    def test_delete_collection(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Deleting a collection should clear the cached reference."""
        chroma_manager.get_or_create_collection()
        chroma_manager.delete_collection()
        # After deletion, a new get_or_create should produce an empty collection
        info = chroma_manager.collection_info()
        assert info.count == 0

    def test_reset_collection(
        self, chroma_manager: ChromaClientManager
    ) -> None:
        """Reset should delete and recreate the collection."""
        collection = chroma_manager.get_or_create_collection()
        collection.add(
            ids=["test-reset"],
            documents=["reset me"],
            embeddings=[[0.5] * 384],
        )
        chroma_manager.reset()
        info = chroma_manager.collection_info()
        assert info.count == 0

    def test_heartbeat(self, chroma_manager: ChromaClientManager) -> None:
        """Heartbeat should return a non-negative timestamp."""
        result = chroma_manager.heartbeat()
        assert isinstance(result, int)
        assert result > 0

    def test_config_property(self, chroma_manager: ChromaClientManager) -> None:
        """Config property should return the original config."""
        config = chroma_manager.config
        assert isinstance(config, ChromaConfig)
        assert config.ephemeral is True
