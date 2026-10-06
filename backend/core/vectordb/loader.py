"""
core/vectordb/loader.py

Phase 4 — Data Loading Pipeline

Loads Phase 3 embeddings (from the IngestionPipeline) into ChromaDB.

Design decisions:
  - Documents are upserted (not inserted) so re-runs are idempotent.
  - Each document ID is deterministic: ``{source_corpus}_{doc_title}_{chunk_idx}``
    so the same corpus can be reloaded without duplicates.
  - Metadata is stored alongside embeddings for downstream filtering and
    provenance tracking in retrieval results.
  - Batch loading with configurable batch size to avoid overwhelming ChromaDB.
  - Supports loading from both a full IngestionResult and from raw
    EmbeddingResult lists for flexibility.
"""

from __future__ import annotations

import hashlib
import re

from pydantic import BaseModel, ConfigDict, Field

from core.ingestion.embedder import EmbeddingResult
from core.ingestion.ingest import IngestionPipeline, IngestionResult

from .chroma_client import ChromaClientManager

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class LoaderConfig(BaseModel):
    """Configuration for the data loading pipeline."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    batch_size: int = Field(
        default=100,
        ge=1,
        description="Number of embeddings to upsert per ChromaDB batch call.",
    )
    clear_before_load: bool = Field(
        default=False,
        description=(
            "If True, delete and recreate the collection before loading. "
            "Useful for full re-ingestion."
        ),
    )


# ---------------------------------------------------------------------------
# Loader Result
# ---------------------------------------------------------------------------


class LoaderResult(BaseModel):
    """Summary of a data loading operation."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    total_loaded: int = Field(
        ...,
        ge=0,
        description="Total number of embeddings loaded into ChromaDB.",
    )
    collection_name: str = Field(
        ...,
        description="Name of the ChromaDB collection loaded into.",
    )
    collection_count: int = Field(
        ...,
        ge=0,
        description="Total document count in the collection after loading.",
    )
    was_cleared: bool = Field(
        ...,
        description="Whether the collection was cleared before loading.",
    )


# ---------------------------------------------------------------------------
# Data Loader
# ---------------------------------------------------------------------------


def _sanitize_id(raw_id: str) -> str:
    """
    Sanitize a string for use as a ChromaDB document ID.

    Replaces non-alphanumeric characters (except hyphens and underscores)
    with underscores and truncates to a reasonable length.

    Args:
        raw_id: The raw identifier string.

    Returns:
        A sanitized string safe for use as a ChromaDB document ID.
    """
    # Replace non-safe chars with underscores
    safe = re.sub(r"[^a-zA-Z0-9_-]", "_", raw_id)
    # Collapse multiple underscores
    safe = re.sub(r"_+", "_", safe)
    # Trim leading/trailing underscores
    safe = safe.strip("_")

    # If still too long, truncate and append a hash suffix for uniqueness
    max_length = 128
    if len(safe) > max_length:
        hash_suffix = hashlib.md5(raw_id.encode("utf-8")).hexdigest()[:8]  # noqa: S324
        safe = safe[: max_length - 9] + "_" + hash_suffix

    return safe


def _make_document_id(embedding: EmbeddingResult) -> str:
    """
    Generate a deterministic document ID for a ChromaDB entry.

    Format: ``{corpus}_{title}_{chunk_index}``

    Args:
        embedding: The embedding result to generate an ID for.

    Returns:
        A deterministic, sanitized document ID string.
    """
    raw = (
        f"{embedding.source_corpus}_{embedding.source_document_title}_chunk_{embedding.chunk_index}"
    )
    return _sanitize_id(raw)


class VectorDBLoader:
    """
    Loads embedding results into ChromaDB.

    Usage::

        loader = VectorDBLoader()
        result = loader.load_from_pipeline()  # runs Phase 3 then loads

    Or with pre-computed embeddings::

        loader = VectorDBLoader()
        result = loader.load_embeddings(embedding_results)
    """

    def __init__(
        self,
        chroma_manager: ChromaClientManager | None = None,
        loader_config: LoaderConfig | None = None,
    ) -> None:
        """
        Initialize the data loader.

        Args:
            chroma_manager: ChromaDB client manager. Creates one with defaults if not provided.
            loader_config: Loading configuration. Uses defaults if not provided.
        """
        self._manager = chroma_manager or ChromaClientManager()
        self._config = loader_config or LoaderConfig()

    @property
    def manager(self) -> ChromaClientManager:
        """The ChromaDB client manager."""
        return self._manager

    @property
    def config(self) -> LoaderConfig:
        """The loader configuration."""
        return self._config

    def load_embeddings(
        self,
        embeddings: list[EmbeddingResult],
    ) -> LoaderResult:
        """
        Load a list of embedding results into ChromaDB.

        Each embedding is upserted with:
          - A deterministic ID (idempotent re-runs)
          - The text as the document content
          - The embedding vector
          - Structured metadata for filtering and provenance

        Args:
            embeddings: List of EmbeddingResult objects from Phase 3.

        Returns:
            LoaderResult with loading statistics.
        """
        if self._config.clear_before_load:
            self._manager.reset()

        collection = self._manager.get_or_create_collection()

        print(f"[START] Loading {len(embeddings)} embeddings into ChromaDB...")

        # Process in batches
        total_loaded = 0
        batch_size = self._config.batch_size

        for batch_start in range(0, len(embeddings), batch_size):
            batch = embeddings[batch_start : batch_start + batch_size]

            ids: list[str] = []
            documents: list[str] = []
            embedding_vectors: list[list[float]] = []
            metadatas: list[dict[str, str | int | float | bool]] = []

            for emb in batch:
                doc_id = _make_document_id(emb)
                ids.append(doc_id)
                documents.append(emb.text)
                embedding_vectors.append(emb.embedding)
                metadatas.append(
                    {
                        "source_corpus": emb.source_corpus,
                        "source_document_title": emb.source_document_title,
                        "source_section": emb.source_section,
                        "chunk_index": emb.chunk_index,
                        "tags": ",".join(emb.tags),
                    }
                )

            collection.upsert(
                ids=ids,
                documents=documents,
                embeddings=embedding_vectors,  # type: ignore[arg-type]
                metadatas=metadatas,  # type: ignore[arg-type]
            )

            total_loaded += len(batch)
            print(
                f"   -> Loaded batch {batch_start // batch_size + 1} "
                f"({total_loaded}/{len(embeddings)} documents)"
            )

        # Get final count
        final_count = collection.count()
        print(f"[OK] Loading complete! Collection now has {final_count} documents.")

        return LoaderResult(
            total_loaded=total_loaded,
            collection_name=self._manager.config.collection_name,
            collection_count=final_count,
            was_cleared=self._config.clear_before_load,
        )

    def load_from_ingestion_result(
        self,
        ingestion_result: IngestionResult,
    ) -> LoaderResult:
        """
        Load embeddings from a Phase 3 IngestionResult.

        Convenience method that extracts the embeddings list from an
        IngestionResult and delegates to ``load_embeddings``.

        Args:
            ingestion_result: The result from Phase 3's IngestionPipeline.

        Returns:
            LoaderResult with loading statistics.
        """
        return self.load_embeddings(ingestion_result.embeddings)

    def load_from_pipeline(
        self,
        pipeline: IngestionPipeline | None = None,
    ) -> LoaderResult:
        """
        Run the Phase 3 ingestion pipeline and load results into ChromaDB.

        This is the primary entry point for a full corpus load — it chains
        Phase 3 (source → chunk → embed) directly into Phase 4 (load).

        Args:
            pipeline: Optional IngestionPipeline instance. Creates one with
                      defaults if not provided.

        Returns:
            LoaderResult with loading statistics.
        """
        if pipeline is None:
            pipeline = IngestionPipeline()

        print("[START] Running Phase 3 → Phase 4 pipeline (ingest → load)...")
        ingestion_result = pipeline.run()
        return self.load_from_ingestion_result(ingestion_result)
