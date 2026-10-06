"""
routers/retrieval.py

Phase 4 — Retrieval API Endpoints

FastAPI router for semantic search over the ChromaDB vector store.
Provides endpoints for:
  - POST /retrieval/search   — Top-K semantic search with optional filters
  - GET  /retrieval/status   — Collection status and document count
  - POST /retrieval/ingest   — Trigger corpus ingestion pipeline

Conventions:
  - No business logic in routers — delegates to core/ functions.
  - All request/response types use Pydantic models from models/.
"""

from __future__ import annotations

from fastapi import APIRouter, HTTPException

from core.ingestion import EmbeddingConfig, IngestionPipeline
from core.vectordb import (
    ChromaClientManager,
    ChromaConfig,
    LoaderConfig,
    VectorDBLoader,
    VectorDBRetriever,
)
from models.retrieval import (
    CollectionStatusResponse,
    IngestionTriggerResponse,
    RetrievalRequest,
    RetrievalResponse,
    RetrievedSnippet,
)

router = APIRouter(
    prefix="/retrieval",
    tags=["Retrieval"],
    responses={
        500: {"description": "Internal server error"},
    },
)


# ---------------------------------------------------------------------------
# Shared instances (lazily initialized)
# ---------------------------------------------------------------------------

# These are module-level so the embedder model is loaded once, not per-request.
_chroma_manager: ChromaClientManager | None = None
_retriever: VectorDBRetriever | None = None


def _get_chroma_manager() -> ChromaClientManager:
    """Get or create the shared ChromaDB client manager."""
    global _chroma_manager  # noqa: PLW0603
    if _chroma_manager is None:
        _chroma_manager = ChromaClientManager()
    return _chroma_manager


def _get_retriever() -> VectorDBRetriever:
    """Get or create the shared retriever instance."""
    global _retriever  # noqa: PLW0603
    if _retriever is None:
        _retriever = VectorDBRetriever(chroma_manager=_get_chroma_manager())
    return _retriever


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post(
    "/search",
    response_model=RetrievalResponse,
    summary="Semantic Search",
    response_description="Top-K most relevant documentation snippets",
)
async def search(request: RetrievalRequest) -> RetrievalResponse:
    """
    Perform semantic search over the engineering corpus.

    Takes a natural-language query and returns the top-K most relevant
    documentation snippets from the ChromaDB vector store. Supports
    optional filtering by corpus, tags, or document title.
    """
    try:
        retriever = _get_retriever()
        raw_results = retriever.query(
            query_text=request.query,
            top_k=request.top_k,
            filter_corpus=request.filter_corpus,
            filter_tags=request.filter_tags,
            filter_document_title=request.filter_document_title,
        )

        snippets = [
            RetrievedSnippet(
                rank=i + 1,
                text=r.text,
                distance=r.distance,
                source_corpus=r.source_corpus,
                source_document_title=r.source_document_title,
                source_section=r.source_section,
                chunk_index=r.chunk_index,
                tags=r.tags,
            )
            for i, r in enumerate(raw_results)
        ]

        return RetrievalResponse(
            query=request.query,
            total_results=len(snippets),
            results=snippets,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Retrieval failed: {exc}",
        ) from exc


@router.get(
    "/status",
    response_model=CollectionStatusResponse,
    summary="Collection Status",
    response_description="ChromaDB collection status and document count",
)
async def collection_status() -> CollectionStatusResponse:
    """
    Get the current status of the ChromaDB engineering corpus collection.

    Returns the collection name, document count, and overall status.
    """
    try:
        manager = _get_chroma_manager()
        info = manager.collection_info()

        status = "ready" if info.count > 0 else "empty"

        return CollectionStatusResponse(
            collection_name=info.name,
            document_count=info.count,
            status=status,
        )
    except Exception as exc:
        return CollectionStatusResponse(
            collection_name="mace_engineering_corpus",
            document_count=0,
            status=f"error: {exc}",
        )


@router.post(
    "/ingest",
    response_model=IngestionTriggerResponse,
    summary="Trigger Corpus Ingestion",
    response_description="Ingestion and loading statistics",
)
async def trigger_ingestion() -> IngestionTriggerResponse:
    """
    Trigger the full Phase 3 → Phase 4 pipeline.

    Runs corpus ingestion (source → chunk → embed) and loads the resulting
    embeddings into ChromaDB. This endpoint is idempotent — re-running
    will upsert existing documents.
    """
    try:
        manager = _get_chroma_manager()

        # Run Phase 3 ingestion
        pipeline = IngestionPipeline()
        ingestion_result = pipeline.run()

        # Load into ChromaDB (Phase 4)
        loader = VectorDBLoader(
            chroma_manager=manager,
            loader_config=LoaderConfig(clear_before_load=True),
        )
        loader_result = loader.load_from_ingestion_result(ingestion_result)

        return IngestionTriggerResponse(
            total_documents_processed=ingestion_result.total_documents,
            total_chunks_created=ingestion_result.total_chunks,
            total_embeddings_loaded=loader_result.total_loaded,
            collection_name=loader_result.collection_name,
            collection_count=loader_result.collection_count,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Ingestion failed: {exc}",
        ) from exc
