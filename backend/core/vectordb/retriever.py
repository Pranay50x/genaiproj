"""
core/vectordb/retriever.py

Phase 4 — Semantic Search & Top-K Retrieval Engine

Provides the retrieval layer for the RAG pipeline. Takes a natural-language
query, embeds it using the same sentence-transformer as Phase 3, and queries
ChromaDB for the top-K most relevant documentation snippets.

Design decisions:
  - Uses the same embedder (SentenceTransformerEmbedder) as Phase 3 to ensure
    query embeddings live in the same vector space as corpus embeddings.
  - Supports metadata filtering (by corpus, tags, document title) for scoped queries.
  - Returns structured RetrievalResult objects with full provenance metadata
    so downstream agents know exactly where each piece of context came from.
  - Configurable top-K with sensible defaults tuned for RAG-augmented prompts.
"""

from __future__ import annotations

from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field

from core.ingestion.embedder import SentenceTransformerEmbedder

from .chroma_client import ChromaClientManager

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class RetrieverConfig(BaseModel):
    """Configuration for the retrieval engine."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description=(
            "Number of top results to return per query. Default 5 balances "
            "context richness with prompt length budget."
        ),
    )
    include_distances: bool = Field(
        default=True,
        description="Whether to include distance scores in retrieval results.",
    )
    include_documents: bool = Field(
        default=True,
        description="Whether to include document text in retrieval results.",
    )
    include_metadatas: bool = Field(
        default=True,
        description="Whether to include metadata in retrieval results.",
    )


# ---------------------------------------------------------------------------
# Retrieval Result
# ---------------------------------------------------------------------------


class RetrievalResult(BaseModel):
    """A single retrieved document from the vector store."""

    model_config = ConfigDict(extra="forbid")

    document_id: str = Field(
        ...,
        description="ChromaDB document ID.",
    )
    text: str = Field(
        ...,
        description="The retrieved document text.",
    )
    distance: float = Field(
        ...,
        description=(
            "Distance score (lower = more similar for cosine distance). "
            "Range depends on the HNSW space metric."
        ),
    )
    source_corpus: str = Field(
        default="",
        description="Which corpus the document belongs to.",
    )
    source_document_title: str = Field(
        default="",
        description="Title of the source document.",
    )
    source_section: str = Field(
        default="",
        description="Section within the source document.",
    )
    chunk_index: int = Field(
        default=0,
        ge=0,
        description="Chunk index within the parent document.",
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Topical tags from the parent document.",
    )


# ---------------------------------------------------------------------------
# Retriever
# ---------------------------------------------------------------------------


class VectorDBRetriever:
    """
    Semantic search engine over the ChromaDB vector store.

    Embeds queries using the same sentence-transformer model as the
    Phase 3 ingestion pipeline, then performs top-K nearest neighbor
    search in ChromaDB.

    Usage::

        retriever = VectorDBRetriever()
        results = retriever.query("circuit breaker pattern")
        for result in results:
            print(result.text, result.distance)

    With metadata filtering::

        results = retriever.query(
            "cost optimization",
            filter_corpus="aws_well_architected",
        )
    """

    def __init__(
        self,
        chroma_manager: ChromaClientManager | None = None,
        embedder: SentenceTransformerEmbedder | None = None,
        config: RetrieverConfig | None = None,
    ) -> None:
        """
        Initialize the retriever.

        Args:
            chroma_manager: ChromaDB client manager. Creates one with defaults if not provided.
            embedder: The sentence-transformer embedder. Creates one with defaults if not provided.
            config: Retrieval configuration. Uses defaults if not provided.
        """
        self._manager = chroma_manager or ChromaClientManager()
        self._embedder = embedder or SentenceTransformerEmbedder()
        self._config = config or RetrieverConfig()

    @property
    def manager(self) -> ChromaClientManager:
        """The ChromaDB client manager."""
        return self._manager

    @property
    def embedder(self) -> SentenceTransformerEmbedder:
        """The sentence-transformer embedder."""
        return self._embedder

    @property
    def config(self) -> RetrieverConfig:
        """The retrieval configuration."""
        return self._config

    def _build_where_filter(
        self,
        filter_corpus: str | None = None,
        filter_tags: list[str] | None = None,
        filter_document_title: str | None = None,
    ) -> dict[str, Any] | None:
        """
        Build a ChromaDB ``where`` filter from optional parameters.

        Args:
            filter_corpus: Filter by corpus source (e.g., "aws_well_architected").
            filter_tags: Filter by tags (any tag must match).
            filter_document_title: Filter by document title.

        Returns:
            A ChromaDB-compatible ``where`` filter dict, or None if no filters.
        """
        conditions: list[dict[str, Any]] = []

        if filter_corpus is not None:
            conditions.append({"source_corpus": {"$eq": filter_corpus}})

        if filter_document_title is not None:
            conditions.append({"source_document_title": {"$eq": filter_document_title}})

        if filter_tags:
            # ChromaDB stores tags as comma-separated string;
            # use $contains for substring matching
            for tag in filter_tags:
                conditions.append({"tags": {"$contains": tag}})

        if not conditions:
            return None

        if len(conditions) == 1:
            return conditions[0]

        return {"$and": conditions}

    def query(
        self,
        query_text: str,
        top_k: int | None = None,
        filter_corpus: str | None = None,
        filter_tags: list[str] | None = None,
        filter_document_title: str | None = None,
    ) -> list[RetrievalResult]:
        """
        Perform semantic search over the vector store.

        Embeds the query text using the same model that produced the corpus
        embeddings, then searches ChromaDB for the top-K nearest neighbors.

        Args:
            query_text: The natural-language query string.
            top_k: Number of results to return. Defaults to config value.
            filter_corpus: Optional filter by corpus source.
            filter_tags: Optional filter by tags.
            filter_document_title: Optional filter by document title.

        Returns:
            List of RetrievalResult objects sorted by relevance (closest first).
        """
        if not query_text or not query_text.strip():
            return []

        k = top_k or self._config.top_k
        collection = self._manager.get_or_create_collection()

        # Embed the query using the same model as the corpus
        query_embedding = self._embedder.embed_single(query_text)

        # Build optional metadata filter
        where_filter = self._build_where_filter(
            filter_corpus=filter_corpus,
            filter_tags=filter_tags,
            filter_document_title=filter_document_title,
        )

        # Build include list
        include_list: list[str] = []
        if self._config.include_documents:
            include_list.append("documents")
        if self._config.include_metadatas:
            include_list.append("metadatas")
        if self._config.include_distances:
            include_list.append("distances")

        # Query ChromaDB
        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": k,
            "include": include_list,
        }
        if where_filter is not None:
            query_kwargs["where"] = where_filter

        raw_results: Any = collection.query(**query_kwargs)

        # Parse results into structured objects
        return self._parse_results(raw_results)

    def query_by_embedding(
        self,
        query_embedding: list[float],
        top_k: int | None = None,
        filter_corpus: str | None = None,
    ) -> list[RetrievalResult]:
        """
        Perform search with a pre-computed embedding vector.

        Useful when the caller has already embedded the query
        (e.g., reusing an embedding from a previous step).

        Args:
            query_embedding: The pre-computed query embedding vector.
            top_k: Number of results to return.
            filter_corpus: Optional filter by corpus source.

        Returns:
            List of RetrievalResult objects sorted by relevance.
        """
        k = top_k or self._config.top_k
        collection = self._manager.get_or_create_collection()

        where_filter = self._build_where_filter(filter_corpus=filter_corpus)

        include_list: list[str] = []
        if self._config.include_documents:
            include_list.append("documents")
        if self._config.include_metadatas:
            include_list.append("metadatas")
        if self._config.include_distances:
            include_list.append("distances")

        query_kwargs: dict[str, Any] = {
            "query_embeddings": [query_embedding],
            "n_results": k,
            "include": include_list,
        }
        if where_filter is not None:
            query_kwargs["where"] = where_filter

        raw_results: dict[str, Any] = cast(dict[str, Any], collection.query(**query_kwargs))
        return self._parse_results(raw_results)

    def _parse_results(self, raw_results: dict[str, Any]) -> list[RetrievalResult]:
        """
        Parse raw ChromaDB query results into RetrievalResult objects.

        Args:
            raw_results: Raw output from collection.query().

        Returns:
            List of structured RetrievalResult objects.
        """
        results: list[RetrievalResult] = []

        ids_list: list[list[str]] = raw_results.get("ids", [[]])
        documents_list: list[list[str]] | None = raw_results.get("documents")
        distances_list: list[list[float]] | None = raw_results.get("distances")
        metadatas_list: list[list[dict[str, Any]]] | None = raw_results.get("metadatas")

        if not ids_list or not ids_list[0]:
            return results

        ids = ids_list[0]
        documents = documents_list[0] if documents_list else [None] * len(ids)
        distances = distances_list[0] if distances_list else [0.0] * len(ids)
        empty_metadata: dict[str, Any] = {}
        metadatas = metadatas_list[0] if metadatas_list else [empty_metadata] * len(ids)

        for i, doc_id in enumerate(ids):
            doc_text = documents[i] if documents[i] is not None else ""
            distance = distances[i] if i < len(distances) else 0.0
            metadata: dict[str, Any] = metadatas[i] if i < len(metadatas) else {}

            # Parse tags from comma-separated string back to list
            tags_str: str = str(metadata.get("tags", ""))
            tags = [t.strip() for t in tags_str.split(",") if t.strip()] if tags_str else []

            chunk_index_raw = metadata.get("chunk_index", 0)
            chunk_index = int(chunk_index_raw) if chunk_index_raw is not None else 0

            results.append(
                RetrievalResult(
                    document_id=doc_id,
                    text=str(doc_text),
                    distance=float(distance),
                    source_corpus=str(metadata.get("source_corpus", "")),
                    source_document_title=str(metadata.get("source_document_title", "")),
                    source_section=str(metadata.get("source_section", "")),
                    chunk_index=chunk_index,
                    tags=tags,
                )
            )

        return results
