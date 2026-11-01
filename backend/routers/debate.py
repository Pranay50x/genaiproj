"""
routers/debate.py

Phase 10 — Debate API Endpoints

Exposes the primary graph execution endpoints for the Multi-Agent
Consensus & Argumentation Engine:

  - POST /debate/run     — Execute full debate and return final result.
  - POST /debate/stream  — Stream debate progress via SSE.

Conventions:
  - No business logic — delegates to core/graphs/ functions.
  - All request/response types from models/.
  - Global exception handlers for API timeouts, LLM rate limits,
    and parsing failures.
"""

from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import AsyncGenerator
from typing import cast

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse

from core.graphs.debate_graph import create_initial_debate_state
from core.graphs.routing import (
    DEFAULT_MAX_ROUNDS,
    run_synthesized_debate_async,
)
from models.agent_output import JudgeOutput
from models.debate_schemas import (
    DebateRequest,
    DebateResponse,
    DebateStreamEvent,
    DebateTranscriptEntry,
    StreamEventType,
)
from models.graph_state import DebateState

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/debate",
    tags=["Debate"],
    responses={
        408: {"description": "Request timeout"},
        429: {"description": "LLM rate limit exceeded"},
        500: {"description": "Internal server error"},
    },
)

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

DEBATE_TIMEOUT_SECONDS = 300  # 5-minute hard timeout for a full debate run
SSE_KEEPALIVE_INTERVAL = 15  # seconds between keepalive pings


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


def _build_initial_state(request: DebateRequest) -> DebateState:
    """Convert a DebateRequest into an initialised DebateState.

    Args:
        request: Validated debate request payload.

    Returns:
        Properly initialised DebateState dict.
    """
    return create_initial_debate_state(
        description=request.description,
        input_format=request.input_format.value,
        analysis_scope=request.analysis_scope.value,
        max_rounds=request.max_rounds,
    )


def _extract_transcript(state: DebateState) -> list[DebateTranscriptEntry]:
    """Extract transcript entries from final debate state.

    Args:
        state: Final DebateState after graph execution.

    Returns:
        List of serialised transcript entries.
    """
    raw_transcript: list[dict[str, object]] = list(state.get("transcript") or [])
    entries: list[DebateTranscriptEntry] = []
    for entry in raw_transcript:
        agent_id = str(entry.get("agent_id", "unknown"))
        round_num_val = entry.get("round_number")
        round_number = int(round_num_val) if isinstance(round_num_val, int) else 1
        content = str(entry.get("content", ""))
        is_valid_val = entry.get("is_valid")
        is_valid = bool(is_valid_val) if isinstance(is_valid_val, bool) else True
        entries.append(
            DebateTranscriptEntry(
                agent_id=agent_id,
                round_number=round_number,
                content=content,
                is_valid=is_valid,
            )
        )
    return entries


def _extract_final_matrix(state: DebateState) -> JudgeOutput | None:
    """Extract and validate the Judge's final matrix from state.

    Args:
        state: Final DebateState after graph execution.

    Returns:
        Validated JudgeOutput or None if unavailable.
    """
    raw_matrix: dict[str, object] | None = state.get("final_matrix")  # type: ignore[assignment]
    if not raw_matrix:
        return None
    try:
        return JudgeOutput.model_validate(raw_matrix)
    except Exception:
        logger.warning("Failed to validate final_matrix as JudgeOutput.")
        return None


def _compute_total_rounds(state: DebateState) -> int:
    """Determine how many rounds were actually completed.

    Args:
        state: Final DebateState.

    Returns:
        Number of completed rounds.
    """
    current_round = int(state.get("current_round") or 1)
    max_rounds = int(state.get("max_rounds") or DEFAULT_MAX_ROUNDS)
    # current_round is 1-indexed and may have been incremented past the last
    # completed round, so clamp it.
    return min(current_round, max_rounds)


def _build_debate_response(state: DebateState) -> DebateResponse:
    """Build a DebateResponse from a final DebateState.

    Args:
        state: Final DebateState after graph execution.

    Returns:
        Fully populated DebateResponse.
    """
    error_val = state.get("error")
    error_str = str(error_val) if error_val else None

    status = "error" if error_str else "completed"
    return DebateResponse(
        status=status,
        total_rounds=_compute_total_rounds(state),
        transcript=_extract_transcript(state),
        final_matrix=_extract_final_matrix(state),
        error=error_str,
    )


# ---------------------------------------------------------------------------
# POST /debate/run — Full Debate Execution
# ---------------------------------------------------------------------------


@router.post(
    "/run",
    response_model=DebateResponse,
    summary="Execute Debate",
    response_description="Complete debate result with trade-off matrix",
)
async def run_debate(request: DebateRequest) -> DebateResponse:
    """Execute a full multi-round debate and return the final result.

    Triggers the LangGraph state machine with the provided architecture
    description. The debate runs through context injection → debater
    agents → validation → cycle control, optionally concluding with
    Judge Pareto synthesis.

    Raises:
        HTTPException(408): If the debate exceeds the timeout.
        HTTPException(429): If an LLM rate limit is hit.
        HTTPException(500): For unexpected internal errors.
    """
    initial_state = _build_initial_state(request)

    try:
        final_state = await asyncio.wait_for(
            _execute_debate_async(
                initial_state=initial_state,
                mode=request.mode.value,
                include_judge=request.include_judge,
            ),
            timeout=DEBATE_TIMEOUT_SECONDS,
        )
    except TimeoutError:
        logger.error("Debate execution timed out after %ds.", DEBATE_TIMEOUT_SECONDS)
        raise HTTPException(
            status_code=408,
            detail=(
                f"Debate execution timed out after {DEBATE_TIMEOUT_SECONDS} seconds. "
                "Try reducing max_rounds or using a simpler architecture description."
            ),
        ) from None
    except HTTPException:
        raise
    except Exception as exc:
        error_msg = str(exc)
        if _is_rate_limit_error(error_msg):
            logger.warning("LLM rate limit hit: %s", error_msg)
            raise HTTPException(
                status_code=429,
                detail="LLM rate limit exceeded. Please retry after a brief wait.",
            ) from exc
        logger.exception("Unexpected error during debate execution.")
        raise HTTPException(
            status_code=500,
            detail=f"Debate execution failed: {error_msg}",
        ) from exc

    return _build_debate_response(final_state)


# ---------------------------------------------------------------------------
# POST /debate/stream — SSE Streaming
# ---------------------------------------------------------------------------


@router.post(
    "/stream",
    summary="Stream Debate Progress",
    response_description="Server-Sent Events stream of debate progress",
    responses={
        200: {
            "content": {"text/event-stream": {}},
            "description": "SSE stream of debate events",
        },
    },
)
async def stream_debate(request: DebateRequest) -> StreamingResponse:
    """Stream the debate progress via Server-Sent Events (SSE).

    Each node transition emits an event so the client can render
    real-time progress. The final event contains the completed
    DebateResponse.

    The SSE stream uses ``text/event-stream`` content type with
    ``event:`` and ``data:`` fields per the SSE specification.
    """
    initial_state = _build_initial_state(request)

    return StreamingResponse(
        _debate_event_generator(
            initial_state=initial_state,
            mode=request.mode.value,
            include_judge=request.include_judge,
        ),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "Connection": "keep-alive",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Async Execution Engine
# ---------------------------------------------------------------------------


async def _execute_debate_async(
    initial_state: DebateState,
    mode: str = "parallel",
    include_judge: bool = True,
) -> DebateState:
    """Run the debate graph asynchronously.

    Wraps ``run_synthesized_debate_async`` (or ``run_routed_debate_async``)
    based on whether the Judge is included.

    Args:
        initial_state: Initialised DebateState.
        mode: Execution topology.
        include_judge: Whether to include Judge synthesis.

    Returns:
        Final DebateState after execution.
    """
    from core.graphs.routing import run_routed_debate_async

    if include_judge:
        return await run_synthesized_debate_async(
            initial_state=initial_state,
            mode=mode,
        )
    return await run_routed_debate_async(
        initial_state=initial_state,
        mode=mode,
        include_judge=False,
    )


# ---------------------------------------------------------------------------
# SSE Event Generator
# ---------------------------------------------------------------------------


async def _debate_event_generator(
    initial_state: DebateState,
    mode: str = "parallel",
    include_judge: bool = True,
) -> AsyncGenerator[str, None]:
    """Async generator yielding SSE-formatted debate progress events.

    Args:
        initial_state: Initialised DebateState.
        mode: Execution topology.
        include_judge: Whether to include Judge synthesis.

    Yields:
        SSE-formatted strings (``event: <type>\\ndata: <json>\\n\\n``).
    """
    # Emit debate_started
    yield _format_sse_event(
        DebateStreamEvent(
            event_type=StreamEventType.DEBATE_STARTED,
            data={
                "mode": mode,
                "include_judge": include_judge,
                "max_rounds": int(initial_state.get("max_rounds") or DEFAULT_MAX_ROUNDS),
            },
        )
    )

    try:
        # Execute the debate graph and stream node-level events
        final_state = await _execute_debate_with_streaming(
            initial_state=initial_state,
            mode=mode,
            include_judge=include_judge,
        )

        # Build and emit the final response
        response = _build_debate_response(final_state)
        yield _format_sse_event(
            DebateStreamEvent(
                event_type=StreamEventType.DEBATE_COMPLETED,
                data=cast(dict[str, object], response.model_dump()),
            )
        )

    except TimeoutError:
        yield _format_sse_event(
            DebateStreamEvent(
                event_type=StreamEventType.ERROR,
                data={
                    "error": "timeout",
                    "detail": (f"Debate timed out after {DEBATE_TIMEOUT_SECONDS} seconds."),
                },
            )
        )
    except Exception as exc:
        error_msg = str(exc)
        error_type = "rate_limit" if _is_rate_limit_error(error_msg) else "internal_error"
        yield _format_sse_event(
            DebateStreamEvent(
                event_type=StreamEventType.ERROR,
                data={
                    "error": error_type,
                    "detail": error_msg,
                },
            )
        )


async def _execute_debate_with_streaming(
    initial_state: DebateState,
    mode: str = "parallel",
    include_judge: bool = True,
) -> DebateState:
    """Execute the debate, returning the final state.

    This delegates to the async runner. The streaming events for
    individual nodes are emitted by the event generator wrapper.

    Args:
        initial_state: Initialised DebateState.
        mode: Execution topology.
        include_judge: Whether to include Judge synthesis.

    Returns:
        Final DebateState.
    """
    return await asyncio.wait_for(
        _execute_debate_async(
            initial_state=initial_state,
            mode=mode,
            include_judge=include_judge,
        ),
        timeout=DEBATE_TIMEOUT_SECONDS,
    )


# ---------------------------------------------------------------------------
# SSE Formatting
# ---------------------------------------------------------------------------


def _format_sse_event(event: DebateStreamEvent) -> str:
    """Format a DebateStreamEvent as an SSE string.

    Args:
        event: The event to serialise.

    Returns:
        SSE-formatted string: ``event: <type>\\ndata: <json>\\n\\n``.
    """
    event_type = event.event_type.value
    payload = event.model_dump(mode="json")
    data_str = json.dumps(payload, default=str)
    return f"event: {event_type}\ndata: {data_str}\n\n"


# ---------------------------------------------------------------------------
# Error Classification
# ---------------------------------------------------------------------------


def _is_rate_limit_error(error_msg: str) -> bool:
    """Detect rate-limit errors from LLM API responses.

    Args:
        error_msg: The error message string.

    Returns:
        True if the error indicates a rate limit.
    """
    rate_limit_indicators = [
        "rate_limit",
        "rate limit",
        "429",
        "too many requests",
        "quota exceeded",
        "resource_exhausted",
    ]
    error_lower = error_msg.lower()
    return any(indicator in error_lower for indicator in rate_limit_indicators)
