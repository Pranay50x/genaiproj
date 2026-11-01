"""
core/vectordb/chroma_client.py

Phase 4 — ChromaDB Client Manager

Manages the ChromaDB client lifecycle with HNSW index configuration optimized
for semantic search over the engineering corpus.

Design decisions:
  - Supports two modes: persistent (connects to a running ChromaDB server via
    HTTP for Docker/production) and ephemeral (in-memory for testing/CI).
  - HNSW index is configured with cosine similarity to match the L2-normalized
    embeddings from sentence-transformers (Phase 3).
  - Collection creation is idempotent — calling ``get_or_create_collection``
    multiple times is safe.
  - The manager exposes a ``CollectionInfo`` model for introspecting the
    collection state without leaking ChromaDB internals.
"""

from __future__ import annotations

import os
from typing import Any

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection
from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class ChromaConfig(BaseModel):
    """Configuration for the ChromaDB connection and collection setup."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    host: str = Field(
        default_factory=lambda: os.environ.get("CHROMA_HOST", "localhost"),
        description="ChromaDB server host. Reads from CHROMA_HOST env var.",
    )
    port: int = Field(
        default_factory=lambda: int(os.environ.get("CHROMA_PORT", "8001")),
        description="ChromaDB server port. Reads from CHROMA_PORT env var.",
    )
    collection_name: str = Field(
        default="mace_engineering_corpus",
        min_length=1,
        max_length=128,
        description="Name of the ChromaDB collection for the engineering corpus.",
    )
    embedding_dimension: int = Field(
        default=384,
        ge=1,
        description=(
            "Expected dimensionality of embedding vectors. Must match the "
            "sentence-transformer model output (default: all-MiniLM-L6-v2 = 384)."
        ),
    )
    hnsw_space: str = Field(
        default="cosine",
        description=(
            "Distance metric for the HNSW index. 'cosine' is used because "
            "embeddings are L2-normalized in Phase 3."
        ),
    )
    hnsw_construction_ef: int = Field(
        default=200,
        ge=10,
        description=(
            "HNSW construction-time expansion factor. Higher = better recall "
            "at indexing time, but slower builds. Default 200 balances quality/speed."
        ),
    )
    hnsw_search_ef: int = Field(
        default=150,
        ge=10,
        description=(
            "HNSW search-time expansion factor. Higher = better recall at query "
            "time, but slower searches. Default 150 for high-quality RAG retrieval."
        ),
    )
    hnsw_m: int = Field(
        default=16,
        ge=4,
        description=(
            "HNSW M parameter (max edges per node). Higher = better recall "
            "but more memory. Default 16 is standard for medium-sized corpora."
        ),
    )
    ephemeral: bool = Field(
        default=False,
        description=(
            "If True, use an in-memory ephemeral client instead of connecting "
            "to a persistent ChromaDB server. Useful for testing."
        ),
    )


# ---------------------------------------------------------------------------
# Collection Info (read-only view)
# ---------------------------------------------------------------------------


class CollectionInfo(BaseModel):
    """Read-only snapshot of a ChromaDB collection's state."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    name: str = Field(..., description="Collection name.")
    count: int = Field(..., ge=0, description="Number of documents in the collection.")
    metadata: dict[str, Any] = Field(
        default_factory=dict,
        description="Collection-level metadata (HNSW config, etc.).",
    )


# ---------------------------------------------------------------------------
# ChromaDB Client Manager
# ---------------------------------------------------------------------------


class ChromaClientManager:
    """
    Manages the ChromaDB client and collection lifecycle.

    Usage::

        manager = ChromaClientManager()  # connects to server
        collection = manager.get_or_create_collection()
        info = manager.collection_info()

    For testing::

        manager = ChromaClientManager(
            config=ChromaConfig(ephemeral=True)
        )
    """

    def __init__(self, config: ChromaConfig | None = None) -> None:
        """
        Initialize the ChromaDB client manager.

        Args:
            config: ChromaDB configuration. Uses defaults (env vars) if not provided.
        """
        self._config = config or ChromaConfig()
        self._client: ClientAPI | None = None
        self._collection: Collection | None = None

    @property
    def config(self) -> ChromaConfig:
        """Return the ChromaDB configuration."""
        return self._config

    def _get_client(self) -> ClientAPI:
        """
        Lazily initialize and return the ChromaDB client.

        Attempts to connect to the configured ChromaDB HTTP server.
        If the server is unreachable (e.g., Docker is not running),
        gracefully falls back to an ephemeral in-memory client so
        local development is not blocked.

        Returns:
            The ChromaDB client (HTTP or ephemeral).
        """
        if self._client is not None:
            return self._client

        if self._config.ephemeral:
            self._client = chromadb.Client()
            print("[OK] ChromaDB ephemeral (in-memory) client initialized.")
        else:
            try:
                http_client = chromadb.HttpClient(
                    host=self._config.host,
                    port=self._config.port,
                )
                http_client.heartbeat()
                self._client = http_client
                print(
                    f"[OK] ChromaDB HTTP client connected: {self._config.host}:{self._config.port}"
                )
            except Exception as exc:
                print(
                    f"[WARN] ChromaDB HTTP server unreachable at "
                    f"{self._config.host}:{self._config.port} ({exc}). "
                    f"Falling back to ephemeral (in-memory) client."
                )
                self._client = chromadb.Client()
                print("[OK] ChromaDB ephemeral (in-memory) fallback client initialized.")

        return self._client

    @property
    def client(self) -> ClientAPI:
        """The ChromaDB client instance (lazily initialized)."""
        return self._get_client()

    def get_or_create_collection(self) -> Collection:
        """
        Get or create the engineering corpus collection with HNSW configuration.

        The collection is configured with:
          - Cosine distance metric (matches L2-normalized embeddings)
          - Tuned HNSW parameters for high-quality RAG retrieval

        Returns:
            The ChromaDB Collection instance.
        """
        if self._collection is not None:
            return self._collection

        client = self._get_client()

        # HNSW index configuration
        hnsw_metadata: dict[str, Any] = {
            "hnsw:space": self._config.hnsw_space,
            "hnsw:construction_ef": self._config.hnsw_construction_ef,
            "hnsw:search_ef": self._config.hnsw_search_ef,
            "hnsw:M": self._config.hnsw_m,
        }

        self._collection = client.get_or_create_collection(
            name=self._config.collection_name,
            metadata=hnsw_metadata,
        )

        print(
            f"[OK] Collection '{self._config.collection_name}' ready "
            f"(HNSW space={self._config.hnsw_space}, "
            f"M={self._config.hnsw_m}, "
            f"ef_construction={self._config.hnsw_construction_ef}, "
            f"ef_search={self._config.hnsw_search_ef})"
        )

        return self._collection

    def collection_info(self) -> CollectionInfo:
        """
        Get a read-only snapshot of the collection's current state.

        Returns:
            CollectionInfo with name, document count, and metadata.

        Raises:
            RuntimeError: If the collection has not been created yet.
        """
        collection = self.get_or_create_collection()

        raw_metadata = collection.metadata
        metadata: dict[str, Any] = dict(raw_metadata) if raw_metadata else {}

        return CollectionInfo(
            name=collection.name,
            count=collection.count(),
            metadata=metadata,
        )

    def delete_collection(self) -> None:
        """
        Delete the collection and reset the cached reference.

        Useful for testing cleanup and re-ingestion scenarios.
        """
        client = self._get_client()

        try:
            client.delete_collection(self._config.collection_name)
            print(f"[OK] Collection '{self._config.collection_name}' deleted.")
        except Exception:
            print(f"[WARN] Collection '{self._config.collection_name}' not found.")

        self._collection = None

    def reset(self) -> None:
        """
        Delete and recreate the collection from scratch.

        Combines delete + create for a clean slate.
        """
        self.delete_collection()
        self.get_or_create_collection()

    def heartbeat(self) -> int:
        """
        Check connectivity to the ChromaDB server.

        Returns:
            The server heartbeat timestamp (nanoseconds).

        Raises:
            ConnectionError: If the server is unreachable.
        """
        client = self._get_client()
        try:
            result: int = client.heartbeat()
            return result
        except Exception as exc:
            msg = f"ChromaDB heartbeat failed: {exc}"
            raise ConnectionError(msg) from exc
