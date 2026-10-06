"""
core/vectordb/

Phase 4: Vector Database Deployment (RAG Setup).

Modules:
  - chroma_client.py  — ChromaDB client manager with HNSW index configuration
  - loader.py         — Data loading pipeline (Phase 3 embeddings → ChromaDB)
  - retriever.py      — Semantic search / top-K retrieval engine

Conventions:
  - ChromaDB is the single vector store; all interactions go through this package.
  - The client manager handles both persistent (Docker) and ephemeral (testing) modes.
  - Retrieval results carry full provenance metadata for downstream traceability.
"""

from .chroma_client import ChromaClientManager, ChromaConfig, CollectionInfo
from .loader import LoaderConfig, LoaderResult, VectorDBLoader
from .retriever import RetrievalResult, RetrieverConfig, VectorDBRetriever

__all__ = [
    # chroma_client
    "ChromaClientManager",
    "ChromaConfig",
    "CollectionInfo",
    # loader
    "LoaderConfig",
    "LoaderResult",
    "VectorDBLoader",
    # retriever
    "RetrievalResult",
    "RetrieverConfig",
    "VectorDBRetriever",
]
