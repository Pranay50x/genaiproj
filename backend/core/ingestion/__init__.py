"""
core/ingestion/

Phase 3: Knowledge Corpus Ingestion pipeline.

Modules:
  - corpus_sources.py  — AWS Well-Architected & system design pattern definitions
  - chunker.py         — Recursive character text splitter
  - embedder.py        — sentence-transformers embedding pipeline
  - ingest.py          — Orchestrator that ties sourcing → chunking → embedding

Conventions:
  - All corpus data is defined as structured source objects (not loose strings).
  - Chunks carry metadata (source document, section, chunk index) for traceability.
  - Embeddings are produced via sentence-transformers and stored as lists of floats.
"""

from .chunker import ChunkMetadata, RecursiveCharacterSplitter, TextChunk
from .corpus_sources import (
    CorpusDocument,
    CorpusSource,
    get_all_corpus_documents,
    get_aws_well_architected_corpus,
    get_system_design_patterns_corpus,
)
from .embedder import EmbeddingConfig, EmbeddingResult, SentenceTransformerEmbedder
from .ingest import IngestionPipeline, IngestionResult

__all__ = [
    # chunker
    "ChunkMetadata",
    "RecursiveCharacterSplitter",
    "TextChunk",
    # corpus_sources
    "CorpusDocument",
    "CorpusSource",
    "get_all_corpus_documents",
    "get_aws_well_architected_corpus",
    "get_system_design_patterns_corpus",
    # embedder
    "EmbeddingConfig",
    "EmbeddingResult",
    "SentenceTransformerEmbedder",
    # ingest
    "IngestionPipeline",
    "IngestionResult",
]
