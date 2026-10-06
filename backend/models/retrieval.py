"""
models/retrieval.py

Phase 4 — Retrieval API Schemas

Pydantic models for the retrieval endpoint request and response payloads.
These models define the contract between the FastAPI router and the
core retrieval engine.

Conventions:
  - All I/O types are defined here — not inline in routers (per CLAUDE.md).
  - Request models validate user input with constraints.
  - Response models carry provenance metadata for downstream consumers.
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field


# ---------------------------------------------------------------------------
# Request Schemas
# ---------------------------------------------------------------------------


class RetrievalRequest(BaseModel):
    """Request payload for the semantic search endpoint."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        ...,
        min_length=1,
        max_length=2000,
        description="Natural-language query for semantic search over the engineering corpus.",
    )
    top_k: int = Field(
        default=5,
        ge=1,
        le=50,
        description="Number of top results to return. Default: 5.",
    )
    filter_corpus: str | None = Field(
        default=None,
        description=(
            "Filter results by corpus source. "
            "Options: 'aws_well_architected', 'system_design_patterns'."
        ),
    )
    filter_tags: list[str] | None = Field(
        default=None,
        description="Filter results by topical tags. All specified tags must match.",
    )
    filter_document_title: str | None = Field(
        default=None,
        description="Filter results by specific document title.",
    )


# ---------------------------------------------------------------------------
# Response Schemas
# ---------------------------------------------------------------------------


class RetrievedSnippet(BaseModel):
    """A single retrieved documentation snippet with provenance metadata."""

    model_config = ConfigDict(extra="forbid")

    rank: int = Field(
        ...,
        ge=1,
        description="Result rank (1 = most relevant).",
    )
    text: str = Field(
        ...,
        description="The retrieved document text.",
    )
    distance: float = Field(
        ...,
        description=(
            "Similarity distance score. Lower = more relevant for cosine distance."
        ),
    )
    source_corpus: str = Field(
        ...,
        description="Which corpus the document belongs to.",
    )
    source_document_title: str = Field(
        ...,
        description="Title of the source document.",
    )
    source_section: str = Field(
        ...,
        description="Section within the source document.",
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


class RetrievalResponse(BaseModel):
    """Response payload for the semantic search endpoint."""

    model_config = ConfigDict(extra="forbid")

    query: str = Field(
        ...,
        description="The original query string.",
    )
    total_results: int = Field(
        ...,
        ge=0,
        description="Number of results returned.",
    )
    results: list[RetrievedSnippet] = Field(
        ...,
        description="Ranked list of retrieved documentation snippets.",
    )


# ---------------------------------------------------------------------------
# Collection Info Response
# ---------------------------------------------------------------------------


class CollectionStatusResponse(BaseModel):
    """Response payload for the collection status endpoint."""

    model_config = ConfigDict(extra="forbid")

    collection_name: str = Field(
        ...,
        description="Name of the ChromaDB collection.",
    )
    document_count: int = Field(
        ...,
        ge=0,
        description="Total number of documents in the collection.",
    )
    status: str = Field(
        ...,
        description="Collection status ('ready', 'empty', 'error').",
    )


# ---------------------------------------------------------------------------
# Ingestion Trigger Response
# ---------------------------------------------------------------------------


class IngestionTriggerResponse(BaseModel):
    """Response payload for the corpus ingestion trigger endpoint."""

    model_config = ConfigDict(extra="forbid")

    total_documents_processed: int = Field(
        ...,
        ge=0,
        description="Number of corpus documents processed.",
    )
    total_chunks_created: int = Field(
        ...,
        ge=0,
        description="Total text chunks created by the splitter.",
    )
    total_embeddings_loaded: int = Field(
        ...,
        ge=0,
        description="Total embeddings loaded into ChromaDB.",
    )
    collection_name: str = Field(
        ...,
        description="Name of the ChromaDB collection.",
    )
    collection_count: int = Field(
        ...,
        ge=0,
        description="Total document count in the collection after loading.",
    )
