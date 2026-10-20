"""
models/graph_state.py

LangGraph state definition for the debate state machine.

LangGraph uses TypedDict (not Pydantic) for its internal state, because
the graph runtime reads/writes keys by name and applies reducer functions.
Pydantic models are used for *I/O validation* at the edges of the system;
TypedDict is used for the *internal graph state* that flows between nodes.

Key data structures:
  - ``DebateMessage``    — a single turn in the debate transcript
  - ``DebateState``      — the full LangGraph state accumulator
"""

from __future__ import annotations

from typing import Annotated, TypedDict

from pydantic import BaseModel, ConfigDict, Field

# ---------------------------------------------------------------------------
# Debate Transcript Entry (Pydantic — for serialization / validation)
# ---------------------------------------------------------------------------


class DebateMessage(BaseModel):
    """
    A single message in the debate transcript.

    Each debater agent and the validation node produce one of these per
    round. The Judge consumes the full list when synthesizing.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    agent_id: str = Field(
        ...,
        description=(
            "Identifier of the agent that produced this message "
            "(e.g., 'cost_optimist', 'security_paranoid', 'judge')."
        ),
    )
    round_number: int = Field(
        ...,
        ge=1,
        description="1-indexed debate round in which this message was emitted.",
    )
    content: str = Field(
        ...,
        min_length=1,
        description="The agent's argument, critique, or synthesis text.",
    )
    raw_json: dict[str, object] | None = Field(
        default=None,
        description=(
            "The raw structured JSON output from the agent, before it was "
            "flattened into ``content``. Retained for audit / debugging."
        ),
    )
    is_valid: bool = Field(
        default=True,
        description="False if the validation node flagged this output as malformed.",
    )
    retry_count: int = Field(
        default=0,
        ge=0,
        description="Number of retries triggered by the validation node.",
    )


# ---------------------------------------------------------------------------
# Validation Metadata
# ---------------------------------------------------------------------------


class ValidationResult(BaseModel):
    """Result produced by the internal validation node (Phase 8)."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    agent_id: str = Field(
        ...,
        description="ID of the agent whose output was validated.",
    )
    is_valid: bool = Field(
        ...,
        description="Whether the output passed schema and logic checks.",
    )
    errors: list[str] = Field(
        default_factory=list,
        description="Human-readable error descriptions (empty when valid).",
    )
    retry_requested: bool = Field(
        default=False,
        description="True if the validation node is requesting a retry.",
    )


# ---------------------------------------------------------------------------
# RAG Context Snippet
# ---------------------------------------------------------------------------


class RetrievedContext(BaseModel):
    """
    A single RAG context snippet retrieved from ChromaDB.

    Injected into agent prompts so their arguments are grounded in
    real engineering documentation.
    """

    model_config = ConfigDict(frozen=True, extra="forbid")

    source_document: str = Field(
        ...,
        description="Name or path of the source document.",
    )
    chunk_text: str = Field(
        ...,
        description="The text chunk retrieved from the vector store.",
    )
    relevance_score: float = Field(
        ...,
        ge=0.0,
        le=1.0,
        description="Cosine-similarity score from ChromaDB (0–1).",
    )


# ---------------------------------------------------------------------------
# LangGraph State Reducers & TypedDict
# ---------------------------------------------------------------------------


def merge_context_lists(
    existing: list[dict[str, object]] | None,
    new_items: list[dict[str, object]] | None,
) -> list[dict[str, object]]:
    """Merge RAG context snippets, deduplicating by text prefix."""
    if not existing:
        return list(new_items or [])
    if not new_items:
        return list(existing)
    seen: set[str] = set()
    merged: list[dict[str, object]] = []
    for item in existing:
        key = str(item.get("chunk_text", ""))[:80]
        if key not in seen:
            seen.add(key)
            merged.append(item)
    for item in new_items:
        key = str(item.get("chunk_text", ""))[:80]
        if key not in seen:
            seen.add(key)
            merged.append(item)
    return merged


def _safe_int(val: object, default: int = 0) -> int:
    """Safely convert an object to an integer."""
    if isinstance(val, int):
        return val
    if isinstance(val, str):
        try:
            return int(val)
        except ValueError:
            return default
    return default


def merge_transcripts(
    existing: list[dict[str, object]] | None,
    new_items: list[dict[str, object]] | None,
) -> list[dict[str, object]]:
    """Merge transcript entries in chronological order, replacing prior attempts on retry."""
    if not existing:
        return list(new_items or [])
    if not new_items:
        return list(existing)

    result = list(existing)
    index_map: dict[tuple[str, int], int] = {}
    for i, item in enumerate(result):
        key = (str(item.get("agent_id", "")), _safe_int(item.get("round_number")))
        index_map[key] = i

    for item in new_items:
        key = (str(item.get("agent_id", "")), _safe_int(item.get("round_number")))
        if key in index_map and _safe_int(item.get("retry_count")) > 0:
            result[index_map[key]] = item
        else:
            index_map[key] = len(result)
            result.append(item)
    return result


def merge_validations(
    existing: list[dict[str, object]] | None,
    new_items: list[dict[str, object]] | None,
) -> list[dict[str, object]]:
    """Merge validation results in chronological order."""
    if not existing:
        return list(new_items or [])
    if not new_items:
        return list(existing)
    return list(existing) + list(new_items)


class DebateState(TypedDict, total=False):
    """
    Full LangGraph state for the debate graph.

    Keys follow the LangGraph convention: each graph node reads from and
    writes to specific keys.  ``total=False`` marks all keys as optional
    so the graph can be initialised incrementally.

    Lifecycle:
      1. ``input_description``  — set once at graph entry.
      2. ``input_format``       — set once at graph entry.
      3. ``architecture_graph`` — populated by the Mermaid parser (Phase 5)
                                  or set directly from user input.
      4. ``active_agents``      — derived from ``analysis_scope``.
      5. ``rag_context``        — populated by RAG retrieval (Phase 4).
      6. ``transcript``         — appended to by each agent node per round.
      7. ``validations``        — appended to by the validation node.
      8. ``current_round``      — incremented by the routing logic.
      9. ``max_rounds``         — termination threshold.
     10. ``is_complete``        — set by the Judge after synthesis.
     11. ``final_matrix``       — the Judge's Pareto trade-off matrix output.
     12. ``error``              — set if a fatal error aborts the run.
    """

    # ---- Inputs (set once) ----
    input_description: str
    input_format: str  # "text" | "mermaid"
    analysis_scope: str  # AnalysisScope value
    architecture_graph: dict[str, object]  # Serialized ArchitectureGraph

    # ---- Agent roster ----
    active_agents: list[str]

    # ---- RAG context (Phase 4) ----
    rag_context: Annotated[list[dict[str, object]], merge_context_lists]

    # ---- Debate transcript ----
    transcript: Annotated[list[dict[str, object]], merge_transcripts]
    validations: Annotated[list[dict[str, object]], merge_validations]

    # ---- Loop control ----
    current_round: int
    max_rounds: int
    is_complete: bool

    # ---- Output ----
    final_matrix: dict[str, object]  # The Judge's trade-off matrix

    # ---- Error handling ----
    error: str | None
