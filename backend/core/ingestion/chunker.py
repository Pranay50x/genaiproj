"""
core/ingestion/chunker.py

Phase 3 — Data Chunking Strategy

Implements a recursive character text splitter that breaks corpus documents
into semantically meaningful chunks suitable for embedding and retrieval.

Design decisions:
  - Splits on paragraph boundaries first (\n\n), then sentences (\\. ),
    then clauses (, ), then words ( ) — preserving semantic coherence.
  - Each chunk carries full provenance metadata from its parent document.
  - Chunk overlap ensures context is not lost at boundary points.
  - Chunk sizes are tuned for sentence-transformer models (typically
    256-512 token context windows → ~1000-2000 chars).
"""

from __future__ import annotations

from pydantic import BaseModel, ConfigDict, Field

from .corpus_sources import CorpusDocument

# ---------------------------------------------------------------------------
# Chunk Output Models
# ---------------------------------------------------------------------------


class ChunkMetadata(BaseModel):
    """Provenance metadata attached to each text chunk."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_document_title: str = Field(
        ...,
        description="Title of the parent corpus document.",
    )
    source_section: str = Field(
        ...,
        description="Section within the parent document.",
    )
    source_corpus: str = Field(
        ...,
        description="Which corpus the document belongs to (e.g., 'aws_well_architected').",
    )
    chunk_index: int = Field(
        ...,
        ge=0,
        description="0-indexed position of this chunk within the document.",
    )
    total_chunks: int = Field(
        ...,
        ge=1,
        description="Total number of chunks produced from the parent document.",
    )
    tags: list[str] = Field(
        default_factory=list,
        description="Topical tags inherited from the parent document.",
    )


class TextChunk(BaseModel):
    """A single text chunk ready for embedding."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    text: str = Field(
        ...,
        min_length=1,
        description="The chunk text content.",
    )
    metadata: ChunkMetadata = Field(
        ...,
        description="Provenance metadata for this chunk.",
    )
    char_count: int = Field(
        ...,
        ge=1,
        description="Character count of the chunk text.",
    )


# ---------------------------------------------------------------------------
# Recursive Character Text Splitter
# ---------------------------------------------------------------------------


class RecursiveCharacterSplitter:
    """
    Recursively splits text using a hierarchy of separators.

    Split hierarchy (tried in order):
      1. Paragraph boundary: ``\\n\\n``
      2. Sentence boundary: ``. ``
      3. Clause boundary: ``, ``
      4. Word boundary: `` ``

    If the text is shorter than ``chunk_size``, it is returned as-is.
    Overlap between consecutive chunks preserves context continuity.
    """

    DEFAULT_SEPARATORS: list[str] = ["\n\n", ". ", ", ", " "]

    def __init__(
        self,
        chunk_size: int = 1000,
        chunk_overlap: int = 200,
        separators: list[str] | None = None,
    ) -> None:
        """
        Initialize the splitter.

        Args:
            chunk_size: Maximum character length of each chunk.
            chunk_overlap: Number of overlapping characters between consecutive chunks.
            separators: Custom separator hierarchy. Defaults to paragraph → sentence →
                        clause → word boundaries.

        Raises:
            ValueError: If chunk_overlap >= chunk_size or either is non-positive.
        """
        if chunk_size <= 0:
            msg = f"chunk_size must be positive, got {chunk_size}"
            raise ValueError(msg)
        if chunk_overlap < 0:
            msg = f"chunk_overlap must be non-negative, got {chunk_overlap}"
            raise ValueError(msg)
        if chunk_overlap >= chunk_size:
            msg = f"chunk_overlap ({chunk_overlap}) must be less than chunk_size ({chunk_size})"
            raise ValueError(msg)

        self._chunk_size = chunk_size
        self._chunk_overlap = chunk_overlap
        self._separators = separators if separators is not None else self.DEFAULT_SEPARATORS

    @property
    def chunk_size(self) -> int:
        """Maximum character length of each chunk."""
        return self._chunk_size

    @property
    def chunk_overlap(self) -> int:
        """Overlap characters between consecutive chunks."""
        return self._chunk_overlap

    def _split_text_recursive(
        self,
        text: str,
        separators: list[str],
    ) -> list[str]:
        """
        Recursively split text using the separator hierarchy.

        Tries each separator in order. For the best separator found,
        splits the text and then recursively processes any fragments
        that exceed chunk_size.

        Args:
            text: The text to split.
            separators: Remaining separators to try (in priority order).

        Returns:
            List of text fragments, each <= chunk_size characters.
        """
        # Base case: text fits in one chunk
        if len(text) <= self._chunk_size:
            stripped = text.strip()
            if stripped:
                return [stripped]
            return []

        # Find the best separator that exists in the text
        best_separator = ""
        remaining_separators: list[str] = []
        for i, sep in enumerate(separators):
            if sep in text:
                best_separator = sep
                remaining_separators = separators[i + 1 :]
                break

        # If no separator found, force-split at chunk_size boundary
        if not best_separator:
            return self._force_split(text)

        # Split on the best separator
        parts = text.split(best_separator)

        # Merge small parts and recursively split large ones
        fragments: list[str] = []
        current_fragment = ""

        for part in parts:
            # Calculate what the merged fragment would look like
            candidate = current_fragment + best_separator + part if current_fragment else part

            if len(candidate) <= self._chunk_size:
                current_fragment = candidate
            else:
                # Flush the current fragment if it has content
                if current_fragment.strip():
                    fragments.append(current_fragment.strip())

                # If the part itself exceeds chunk_size, recurse with finer separators
                if len(part) > self._chunk_size:
                    sub_fragments = self._split_text_recursive(part, remaining_separators)
                    fragments.extend(sub_fragments)
                    current_fragment = ""
                else:
                    current_fragment = part

        # Flush any remaining content
        if current_fragment.strip():
            fragments.append(current_fragment.strip())

        return fragments

    def _force_split(self, text: str) -> list[str]:
        """
        Force-split text at exact chunk_size boundaries.

        Used as a last resort when no separator can reduce the text
        below chunk_size.

        Args:
            text: The text to force-split.

        Returns:
            List of text fragments.
        """
        fragments: list[str] = []
        start = 0
        while start < len(text):
            end = min(start + self._chunk_size, len(text))
            fragment = text[start:end].strip()
            if fragment:
                fragments.append(fragment)
            start = end - self._chunk_overlap if end < len(text) else end
        return fragments

    def _apply_overlap(self, fragments: list[str]) -> list[str]:
        """
        Apply overlap between consecutive fragments.

        Takes the last ``chunk_overlap`` characters from each fragment
        and prepends them to the next fragment, ensuring context
        continuity at chunk boundaries.

        Args:
            fragments: List of non-overlapping text fragments.

        Returns:
            List of fragments with overlap applied.
        """
        if len(fragments) <= 1 or self._chunk_overlap == 0:
            return fragments

        overlapped: list[str] = [fragments[0]]
        for i in range(1, len(fragments)):
            prev = fragments[i - 1]
            overlap_text = prev[-self._chunk_overlap :] if len(prev) > self._chunk_overlap else prev
            merged = overlap_text + " " + fragments[i]
            # Trim to chunk_size if overlap pushes us over
            if len(merged) > self._chunk_size:
                merged = merged[: self._chunk_size].strip()
            overlapped.append(merged.strip())

        return overlapped

    def split_text(self, text: str) -> list[str]:
        """
        Split text into chunks using the recursive character strategy.

        Args:
            text: The raw text to split.

        Returns:
            List of text chunks, each with overlap applied.
        """
        if not text or not text.strip():
            return []

        fragments = self._split_text_recursive(text.strip(), self._separators)
        return self._apply_overlap(fragments)

    def split_document(self, document: CorpusDocument) -> list[TextChunk]:
        """
        Split a corpus document into typed TextChunk objects.

        Each chunk carries full provenance metadata from the parent document.

        Args:
            document: The corpus document to split.

        Returns:
            List of TextChunk objects ready for embedding.
        """
        raw_chunks = self.split_text(document.content)

        total = len(raw_chunks) if raw_chunks else 1
        chunks: list[TextChunk] = []

        for idx, text in enumerate(raw_chunks):
            metadata = ChunkMetadata(
                source_document_title=document.title,
                source_section=document.section,
                source_corpus=document.source.value,
                chunk_index=idx,
                total_chunks=total,
                tags=list(document.tags),
            )
            chunks.append(
                TextChunk(
                    text=text,
                    metadata=metadata,
                    char_count=len(text),
                )
            )

        return chunks

    def split_documents(self, documents: list[CorpusDocument]) -> list[TextChunk]:
        """
        Split multiple corpus documents into typed TextChunk objects.

        Args:
            documents: List of corpus documents to split.

        Returns:
            Combined list of TextChunk objects from all documents.
        """
        all_chunks: list[TextChunk] = []
        for doc in documents:
            all_chunks.extend(self.split_document(doc))
        return all_chunks
