"""
core/ingestion/ingest.py

Phase 3 — Ingestion Orchestrator

Ties together the three sub-components of Phase 3:
  1. Corpus sourcing (corpus_sources.py)
  2. Text chunking (chunker.py)
  3. Embedding generation (embedder.py)

Provides a single ``IngestionPipeline`` class that runs the full
source → chunk → embed pipeline and returns structured results
ready for loading into ChromaDB (Phase 4).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .chunker import RecursiveCharacterSplitter, TextChunk
from .corpus_sources import CorpusDocument, get_all_corpus_documents
from .embedder import EmbeddingConfig, EmbeddingResult, SentenceTransformerEmbedder

# ---------------------------------------------------------------------------
# Ingestion Result
# ---------------------------------------------------------------------------


class IngestionResult(BaseModel):
    """Summary of a complete ingestion pipeline run."""

    model_config = ConfigDict(extra="forbid", protected_namespaces=())

    total_documents: int = Field(
        ...,
        ge=0,
        description="Number of corpus documents processed.",
    )
    total_chunks: int = Field(
        ...,
        ge=0,
        description="Total number of text chunks produced.",
    )
    total_embeddings: int = Field(
        ...,
        ge=0,
        description="Total number of embeddings generated.",
    )
    embedding_dimension: int = Field(
        ...,
        ge=1,
        description="Dimensionality of each embedding vector.",
    )
    model_name: str = Field(
        ...,
        description="Name of the embedding model used.",
    )
    is_fallback_mode: bool = Field(
        ...,
        description="True if hash-based fallback embeddings were used.",
    )
    chunks: list[TextChunk] = Field(
        ...,
        description="All text chunks produced by the chunker.",
    )
    embeddings: list[EmbeddingResult] = Field(
        ...,
        description="All embedding results with vectors and metadata.",
    )


# ---------------------------------------------------------------------------
# Ingestion Pipeline
# ---------------------------------------------------------------------------


class IngestionPipeline:
    """
    Orchestrates the full Phase 3 ingestion pipeline.

    Usage::

        pipeline = IngestionPipeline()
        result = pipeline.run()
        print(f"Produced {result.total_embeddings} embeddings")

    The pipeline is stateless — each ``run()`` call processes the entire
    corpus from scratch. Phase 4 will handle incremental updates.
    """

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        embedding_config: EmbeddingConfig | None = None,
    ) -> None:
        """
        Initialize the ingestion pipeline.

        Args:
            chunk_size: Maximum character length of each text chunk.
            chunk_overlap: Overlap characters between consecutive chunks.
            embedding_config: Configuration for the embedding model.
        """
        self._splitter = RecursiveCharacterSplitter(
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        )
        self._embedder = SentenceTransformerEmbedder(config=embedding_config)

    @property
    def splitter(self) -> RecursiveCharacterSplitter:
        """The text splitter instance."""
        return self._splitter

    @property
    def embedder(self) -> SentenceTransformerEmbedder:
        """The embedder instance."""
        return self._embedder

    def run(
        self,
        documents: list[CorpusDocument] | None = None,
    ) -> IngestionResult:
        """
        Execute the full ingestion pipeline.

        Steps:
          1. Source all corpus documents (or use provided ones).
          2. Chunk each document using the recursive character splitter.
          3. Embed all chunks using the sentence-transformer model.

        Args:
            documents: Optional list of documents to process. If None,
                       uses the full built-in corpus.

        Returns:
            IngestionResult containing chunks, embeddings, and statistics.
        """
        # Step 1: Source documents
        if documents is None:
            documents = get_all_corpus_documents()

        print(f"[START] Phase 3 Ingestion: Processing {len(documents)} corpus documents...")

        # Step 2: Chunk documents
        print("[STEP] Chunking documents with recursive character splitter...")
        all_chunks = self._splitter.split_documents(documents)
        print(
            f"   -> Produced {len(all_chunks)} chunks "
            f"(chunk_size={self._splitter.chunk_size}, "
            f"overlap={self._splitter.chunk_overlap})"
        )

        # Step 3: Embed chunks
        print("[STEP] Generating embeddings...")
        all_embeddings = self._embedder.embed_chunks(all_chunks)
        print(
            f"   -> Generated {len(all_embeddings)} embeddings "
            f"(dim={self._embedder.config.embedding_dimension}, "
            f"model={self._embedder.config.model_name})"
        )

        # Build result
        result = IngestionResult(
            total_documents=len(documents),
            total_chunks=len(all_chunks),
            total_embeddings=len(all_embeddings),
            embedding_dimension=self._embedder.config.embedding_dimension,
            model_name=self._embedder.config.model_name,
            is_fallback_mode=self._embedder.is_fallback_mode,
            chunks=all_chunks,
            embeddings=all_embeddings,
        )

        print("[OK] Phase 3 Ingestion complete!")
        print(f"   [DOCS] Documents: {result.total_documents}")
        print(f"   [CHUNKS] Chunks: {result.total_chunks}")
        print(f"   [EMBEDDINGS] Embeddings: {result.total_embeddings}")
        print(f"   [DIMENSION] Dimension: {result.embedding_dimension}")
        print(f"   [MODE] Fallback mode: {result.is_fallback_mode}")

        return result

    def run_chunking_only(
        self,
        documents: list[CorpusDocument] | None = None,
    ) -> list[TextChunk]:
        """
        Run only the sourcing and chunking stages (skip embedding).

        Useful for inspecting chunk quality before committing to
        the full embedding pipeline.

        Args:
            documents: Optional list of documents. If None, uses full corpus.

        Returns:
            List of TextChunk objects.
        """
        if documents is None:
            documents = get_all_corpus_documents()

        return self._splitter.split_documents(documents)
