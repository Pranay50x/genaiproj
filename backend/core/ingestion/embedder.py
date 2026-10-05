"""
core/ingestion/embedder.py

Phase 3 — Embedding Pipeline

Integrates a sentence-transformer model to convert text chunks into dense
vector embeddings suitable for semantic search in ChromaDB.

Design decisions:
  - Uses the ``all-MiniLM-L6-v2`` model by default: 384-dimensional embeddings,
    fast inference, excellent quality-to-speed ratio for RAG pipelines.
  - Supports batch embedding for efficient GPU/CPU utilization.
  - Each EmbeddingResult carries the original text, embedding vector, and
    full provenance metadata for downstream traceability.
  - The embedder is lazily initialized to avoid loading the model at import time.
  - Provides a fallback hash-based embedding for environments where
    sentence-transformers is not installed (testing, CI).
"""

from __future__ import annotations

import hashlib
import math
from typing import TYPE_CHECKING

from pydantic import BaseModel, ConfigDict, Field

from .chunker import TextChunk

if TYPE_CHECKING:
    pass


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class EmbeddingConfig(BaseModel):
    """Configuration for the embedding pipeline."""

    model_config = ConfigDict(
        frozen=True, extra="forbid", protected_namespaces=()
    )

    model_name: str = Field(
        default="all-MiniLM-L6-v2",
        description=(
            "Name of the sentence-transformers model to use. "
            "Default: all-MiniLM-L6-v2 (384 dims, fast, high quality)."
        ),
    )
    embedding_dimension: int = Field(
        default=384,
        ge=1,
        description="Dimensionality of the output embedding vectors.",
    )
    batch_size: int = Field(
        default=32,
        ge=1,
        description="Number of texts to embed in each batch.",
    )
    normalize_embeddings: bool = Field(
        default=True,
        description="Whether to L2-normalize embeddings (required for cosine similarity).",
    )
    show_progress_bar: bool = Field(
        default=True,
        description="Whether to show a progress bar during embedding.",
    )
    device: str | None = Field(
        default=None,
        description=("Device to use for inference ('cpu', 'cuda', 'mps'). None = auto-detect."),
    )


# ---------------------------------------------------------------------------
# Embedding Result
# ---------------------------------------------------------------------------


class EmbeddingResult(BaseModel):
    """A text chunk with its computed embedding vector."""

    model_config = ConfigDict(extra="forbid")

    text: str = Field(
        ...,
        description="The original chunk text that was embedded.",
    )
    embedding: list[float] = Field(
        ...,
        description="Dense vector embedding of the text.",
    )
    source_document_title: str = Field(
        ...,
        description="Title of the source document.",
    )
    source_section: str = Field(
        ...,
        description="Section within the source document.",
    )
    source_corpus: str = Field(
        ...,
        description="Corpus origin identifier.",
    )
    chunk_index: int = Field(
        ...,
        ge=0,
        description="Chunk index within the parent document.",
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Topical tags from the parent document.",
    )


# ---------------------------------------------------------------------------
# Sentence Transformer Embedder
# ---------------------------------------------------------------------------


class SentenceTransformerEmbedder:
    """
    Embedding pipeline using sentence-transformers.

    Lazily loads the model on first use. Falls back to a deterministic
    hash-based embedding if sentence-transformers is not installed,
    enabling testing and CI without ML dependencies.

    Usage::

        embedder = SentenceTransformerEmbedder()
        results = embedder.embed_chunks(chunks)
    """

    def __init__(self, config: EmbeddingConfig | None = None) -> None:
        """
        Initialize the embedder.

        Args:
            config: Embedding configuration. Uses defaults if not provided.
        """
        self._config = config or EmbeddingConfig()
        self._model: object | None = None
        self._use_fallback = False

    @property
    def config(self) -> EmbeddingConfig:
        """Return the embedding configuration."""
        return self._config

    @property
    def is_fallback_mode(self) -> bool:
        """True if using hash-based fallback instead of sentence-transformers."""
        return self._use_fallback

    def _load_model(self) -> None:
        """
        Lazily load the sentence-transformer model.

        Falls back to hash-based embeddings if the library is not available.
        """
        if self._model is not None or self._use_fallback:
            return

        try:
            from sentence_transformers import SentenceTransformer  # type: ignore[import-untyped]

            kwargs: dict[str, object] = {}
            if self._config.device is not None:
                kwargs["device"] = self._config.device

            self._model = SentenceTransformer(
                self._config.model_name,
                **kwargs,  # type: ignore[arg-type]
            )
            print(f"[OK] Loaded sentence-transformer model: {self._config.model_name}")
        except ImportError:
            self._use_fallback = True
            print(
                "[WARN] sentence-transformers not installed. "
                "Using deterministic hash-based fallback embeddings."
            )

    def _hash_embedding(self, text: str) -> list[float]:
        """
        Generate a deterministic embedding from text using SHA-256 hashing.

        This is a fallback for environments without sentence-transformers.
        The embeddings are NOT semantically meaningful — they are only
        useful for testing the pipeline end-to-end.

        Args:
            text: The text to embed.

        Returns:
            A list of floats with length equal to ``embedding_dimension``.
        """
        dim = self._config.embedding_dimension
        hash_bytes = hashlib.sha256(text.encode("utf-8")).digest()

        # Extend hash bytes to cover the full dimension
        extended = hash_bytes
        while len(extended) < dim * 4:
            extended += hashlib.sha256(extended).digest()

        # Convert to floats in [-1, 1]
        embedding: list[float] = []
        for i in range(dim):
            byte_val = extended[i]
            embedding.append((byte_val / 127.5) - 1.0)

        # L2-normalize if configured
        if self._config.normalize_embeddings:
            norm = math.sqrt(sum(x * x for x in embedding))
            if norm > 0:
                embedding = [x / norm for x in embedding]

        return embedding

    def embed_texts(self, texts: list[str]) -> list[list[float]]:
        """
        Embed a list of raw text strings.

        Args:
            texts: List of text strings to embed.

        Returns:
            List of embedding vectors (one per input text).
        """
        self._load_model()

        if self._use_fallback:
            return [self._hash_embedding(text) for text in texts]

        # Use the sentence-transformer model
        model = self._model
        if model is None:
            msg = "Model failed to load and fallback is not active"
            raise RuntimeError(msg)

        # sentence-transformers encode() returns numpy arrays
        embeddings_array: object = model.encode(  # type: ignore[union-attr]
            texts,
            batch_size=self._config.batch_size,
            normalize_embeddings=self._config.normalize_embeddings,
            show_progress_bar=self._config.show_progress_bar,
        )

        # Convert numpy arrays to lists of floats
        results: list[list[float]] = []
        for emb in embeddings_array:  # type: ignore[union-attr]
            results.append([float(x) for x in emb])  # type: ignore[union-attr]

        return results

    def embed_chunks(self, chunks: list[TextChunk]) -> list[EmbeddingResult]:
        """
        Embed a list of TextChunk objects.

        Processes chunks in batches for efficiency and attaches full
        provenance metadata to each result.

        Args:
            chunks: List of TextChunk objects from the chunker.

        Returns:
            List of EmbeddingResult objects with embeddings and metadata.
        """
        if not chunks:
            return []

        # Extract texts for batch embedding
        texts = [chunk.text for chunk in chunks]
        embeddings = self.embed_texts(texts)

        # Pair embeddings with metadata
        results: list[EmbeddingResult] = []
        for chunk, embedding in zip(chunks, embeddings, strict=True):
            results.append(
                EmbeddingResult(
                    text=chunk.text,
                    embedding=embedding,
                    source_document_title=chunk.metadata.source_document_title,
                    source_section=chunk.metadata.source_section,
                    source_corpus=chunk.metadata.source_corpus,
                    chunk_index=chunk.metadata.chunk_index,
                    tags=list(chunk.metadata.tags),
                )
            )

        return results

    def embed_single(self, text: str) -> list[float]:
        """
        Embed a single text string.

        Convenience method for embedding individual queries at retrieval time.

        Args:
            text: The text to embed.

        Returns:
            The embedding vector as a list of floats.
        """
        results = self.embed_texts([text])
        return results[0]
