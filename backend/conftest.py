"""
Pytest configuration and shared fixtures for the MACE backend test suite.
"""

from __future__ import annotations

import sys
from collections.abc import Generator
from pathlib import Path

import pytest

# Ensure the backend directory is on sys.path so imports resolve correctly
backend_dir = str(Path(__file__).parent)
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from core.ingestion.embedder import EmbeddingResult  # noqa: E402
from core.vectordb.chroma_client import ChromaClientManager, ChromaConfig  # noqa: E402


@pytest.fixture()
def ephemeral_chroma_config() -> ChromaConfig:
    """Create a ChromaConfig pointing to an ephemeral (in-memory) ChromaDB."""

    return ChromaConfig(ephemeral=True)


@pytest.fixture()
def chroma_manager(
    ephemeral_chroma_config: ChromaConfig,
) -> Generator[ChromaClientManager, None, None]:
    """Create a ChromaClientManager with ephemeral backend for testing."""

    manager = ChromaClientManager(config=ephemeral_chroma_config)
    yield manager  # type: ignore[misc]
    # Cleanup: delete the test collection
    try:
        manager.delete_collection()
    except Exception:
        pass


@pytest.fixture()
def sample_embedding_results() -> list[EmbeddingResult]:
    """Create sample EmbeddingResult objects for testing the loader."""

    results: list[EmbeddingResult] = []
    for i in range(10):
        # Create a simple deterministic embedding (384-dim)
        embedding = [float(i * 0.01 + j * 0.001) for j in range(384)]
        # L2-normalize
        import math

        norm = math.sqrt(sum(x * x for x in embedding))
        if norm > 0:
            embedding = [x / norm for x in embedding]

        results.append(
            EmbeddingResult(
                text=f"Sample text for chunk {i}. This discusses architecture pattern {i}.",
                embedding=embedding,
                source_document_title=f"Test Document {i // 3}",
                source_section=f"Section {i % 3}",
                source_corpus="aws_well_architected" if i % 2 == 0 else "system_design_patterns",
                chunk_index=i,
                tags=["test", "architecture"] if i % 2 == 0 else ["test", "patterns"],
            )
        )
    return results
