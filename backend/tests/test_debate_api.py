# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false, reportPrivateUsage=false
# pyright: reportTypedDictNotRequiredAccess=false
"""
tests/test_debate_api.py

Phase 10 — Unit & Integration Test Suite for API Endpoint Integration

Tests:
  - DebateRequest model validation (defaults, constraints, extra fields)
  - DebateResponse model construction
  - DebateStreamEvent model construction
  - DebateErrorResponse model construction
  - POST /debate/run endpoint (success, timeout, rate limit, internal error)
  - POST /debate/stream endpoint (SSE format, error events)
  - Error classification helper (_is_rate_limit_error)
  - Transcript extraction and matrix extraction helpers
"""

from __future__ import annotations

import json
from typing import Any
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from main import app
from models.agent_output import (
    JudgeOutput,
)
from models.debate_schemas import (
    DebateErrorResponse,
    DebateMode,
    DebateRequest,
    DebateResponse,
    DebateStreamEvent,
    DebateTranscriptEntry,
    StreamEventType,
)
from models.graph_state import DebateState
from models.input_schemas import AnalysisScope, InputFormat
from routers.debate import (
    _build_debate_response,
    _build_initial_state,
    _compute_total_rounds,
    _extract_final_matrix,
    _extract_transcript,
    _format_sse_event,
    _is_rate_limit_error,
)

client = TestClient(app)


# ---------------------------------------------------------------------------
# 1. DebateRequest Model Tests
# ---------------------------------------------------------------------------


class TestDebateRequest:
    """Tests for DebateRequest Pydantic model."""

    def test_defaults(self) -> None:
        """Test default field values."""
        req = DebateRequest(description="A simple three-tier web architecture")
        assert req.input_format == InputFormat.TEXT
        assert req.analysis_scope == AnalysisScope.FULL
        assert req.max_rounds == 3
        assert req.mode == DebateMode.PARALLEL
        assert req.include_judge is True

    def test_custom_values(self) -> None:
        """Test construction with custom values."""
        req = DebateRequest(
            description="graph TD\n  A --> B",
            input_format=InputFormat.MERMAID,
            analysis_scope=AnalysisScope.COST_VS_SECURITY,
            max_rounds=2,
            mode=DebateMode.SEQUENTIAL,
            include_judge=False,
        )
        assert req.input_format == InputFormat.MERMAID
        assert req.analysis_scope == AnalysisScope.COST_VS_SECURITY
        assert req.max_rounds == 2
        assert req.mode == DebateMode.SEQUENTIAL
        assert req.include_judge is False

    def test_description_min_length(self) -> None:
        """Test description minimum length constraint."""
        with pytest.raises(ValidationError):
            DebateRequest(description="short")

    def test_description_max_length(self) -> None:
        """Test description maximum length constraint."""
        with pytest.raises(ValidationError):
            DebateRequest(description="x" * 10_001)

    def test_max_rounds_bounds(self) -> None:
        """Test max_rounds must be 1-5."""
        with pytest.raises(ValidationError):
            DebateRequest(
                description="A valid architecture description here",
                max_rounds=0,
            )
        with pytest.raises(ValidationError):
            DebateRequest(
                description="A valid architecture description here",
                max_rounds=6,
            )

    def test_extra_fields_forbidden(self) -> None:
        """Test that extra fields are rejected."""
        with pytest.raises(ValidationError):
            DebateRequest(
                description="A valid architecture description here",
                unexpected="disallowed",  # pyright: ignore[reportCallIssue]
            )


# ---------------------------------------------------------------------------
# 2. DebateResponse Model Tests
# ---------------------------------------------------------------------------


class TestDebateResponse:
    """Tests for DebateResponse Pydantic model."""

    def test_minimal_response(self) -> None:
        """Test constructing a minimal completed response."""
        resp = DebateResponse(
            status="completed",
            total_rounds=3,
        )
        assert resp.status == "completed"
        assert resp.total_rounds == 3
        assert resp.transcript == []
        assert resp.final_matrix is None
        assert resp.error is None

    def test_response_with_transcript(self) -> None:
        """Test response with transcript entries."""
        entries = [
            DebateTranscriptEntry(
                agent_id="cost_optimist",
                round_number=1,
                content="Reduce compute costs by switching to spot instances.",
            ),
        ]
        resp = DebateResponse(
            status="completed",
            total_rounds=1,
            transcript=entries,
        )
        assert len(resp.transcript) == 1
        assert resp.transcript[0].agent_id == "cost_optimist"

    def test_error_response(self) -> None:
        """Test response with error status."""
        resp = DebateResponse(
            status="error",
            total_rounds=0,
            error="Debate timed out.",
        )
        assert resp.status == "error"
        assert resp.error == "Debate timed out."


# ---------------------------------------------------------------------------
# 3. DebateStreamEvent Model Tests
# ---------------------------------------------------------------------------


class TestDebateStreamEvent:
    """Tests for DebateStreamEvent Pydantic model."""

    def test_basic_event(self) -> None:
        """Test constructing a basic stream event."""
        event = DebateStreamEvent(
            event_type=StreamEventType.DEBATE_STARTED,
            data={"mode": "parallel"},
        )
        assert event.event_type == StreamEventType.DEBATE_STARTED
        assert event.node_name is None
        assert event.data == {"mode": "parallel"}

    def test_node_event(self) -> None:
        """Test constructing a node-level event."""
        event = DebateStreamEvent(
            event_type=StreamEventType.NODE_COMPLETED,
            node_name="cost_optimist",
            round_number=2,
            data={"agent_id": "cost_optimist"},
        )
        assert event.node_name == "cost_optimist"
        assert event.round_number == 2


# ---------------------------------------------------------------------------
# 4. DebateErrorResponse Model Tests
# ---------------------------------------------------------------------------


class TestDebateErrorResponse:
    """Tests for DebateErrorResponse model."""

    def test_construction(self) -> None:
        """Test error response construction."""
        err = DebateErrorResponse(
            error="timeout",
            detail="Debate timed out after 300 seconds.",
            status_code=408,
        )
        assert err.error == "timeout"
        assert err.status_code == 408

    def test_status_code_bounds(self) -> None:
        """Test status_code must be 400-599."""
        with pytest.raises(ValidationError):
            DebateErrorResponse(
                error="bad",
                detail="Invalid",
                status_code=200,
            )


# ---------------------------------------------------------------------------
# 5. Helper Function Tests
# ---------------------------------------------------------------------------


class TestHelpers:
    """Tests for router helper functions."""

    def test_build_initial_state(self) -> None:
        """Test _build_initial_state creates proper DebateState."""
        req = DebateRequest(description="A microservices architecture with 5 services")
        state = _build_initial_state(req)
        assert state["input_description"] == req.description
        assert state["input_format"] == "text"
        assert state["analysis_scope"] == "full"
        assert state["max_rounds"] == 3
        assert state["current_round"] == 1
        assert state["is_complete"] is False

    def test_extract_transcript_empty(self) -> None:
        """Test transcript extraction from empty state."""
        state: DebateState = {"transcript": []}  # type: ignore[typeddict-item]
        entries = _extract_transcript(state)
        assert entries == []

    def test_extract_transcript_with_entries(self) -> None:
        """Test transcript extraction with valid entries."""
        state: DebateState = {
            "transcript": [
                {
                    "agent_id": "cost_optimist",
                    "round_number": 1,
                    "content": "Use spot instances for cost savings.",
                    "is_valid": True,
                },
                {
                    "agent_id": "security_paranoid",
                    "round_number": 1,
                    "content": "Enforce zero-trust on all endpoints.",
                    "is_valid": True,
                },
            ],
        }  # type: ignore[typeddict-item]
        entries = _extract_transcript(state)
        assert len(entries) == 2
        assert entries[0].agent_id == "cost_optimist"
        assert entries[1].agent_id == "security_paranoid"

    def test_extract_final_matrix_none(self) -> None:
        """Test matrix extraction when not present."""
        state: DebateState = {}  # type: ignore[typeddict-item]
        result = _extract_final_matrix(state)
        assert result is None

    def test_extract_final_matrix_valid(self) -> None:
        """Test matrix extraction with valid JudgeOutput data."""
        matrix_data: dict[str, object] = {
            "recommended_architecture": (
                "A balanced three-tier architecture with auto-scaling "
                "and WAF protection at the edge."
            ),
            "trade_off_matrix": [
                {
                    "decision": "Use Aurora Serverless instead of RDS Provisioned",
                    "cost_impact": "-30% monthly",
                    "security_impact": "neutral",
                    "scalability_impact": "+improved auto-scaling",
                    "risk_severity": "low",
                    "pareto_dominant": True,
                },
            ],
            "sacrificed_metrics": [],
            "mandatory_mitigations": [],
            "consensus_points": [],
            "unresolved_tensions": [],
            "debate_summary": "All agents converged on Aurora Serverless.",
        }
        state: DebateState = {"final_matrix": matrix_data}  # type: ignore[typeddict-item]
        result = _extract_final_matrix(state)
        assert result is not None
        assert isinstance(result, JudgeOutput)

    def test_compute_total_rounds(self) -> None:
        """Test round computation logic."""
        state: DebateState = {
            "current_round": 3,
            "max_rounds": 3,
        }  # type: ignore[typeddict-item]
        assert _compute_total_rounds(state) == 3

    def test_compute_total_rounds_clamped(self) -> None:
        """Test round computation clamps to max_rounds."""
        state: DebateState = {
            "current_round": 5,
            "max_rounds": 3,
        }  # type: ignore[typeddict-item]
        assert _compute_total_rounds(state) == 3

    def test_build_debate_response_completed(self) -> None:
        """Test building a completed response from state."""
        state: DebateState = {
            "current_round": 2,
            "max_rounds": 3,
            "transcript": [],
            "is_complete": True,
        }  # type: ignore[typeddict-item]
        resp = _build_debate_response(state)
        assert resp.status == "completed"
        assert resp.total_rounds == 2

    def test_build_debate_response_error(self) -> None:
        """Test building an error response from state."""
        state: DebateState = {
            "current_round": 1,
            "max_rounds": 3,
            "transcript": [],
            "error": "LLM API returned 500",
        }  # type: ignore[typeddict-item]
        resp = _build_debate_response(state)
        assert resp.status == "error"
        assert resp.error == "LLM API returned 500"


# ---------------------------------------------------------------------------
# 6. Rate Limit Detection Tests
# ---------------------------------------------------------------------------


class TestRateLimitDetection:
    """Tests for _is_rate_limit_error."""

    def test_rate_limit_indicators(self) -> None:
        """Test known rate limit error patterns."""
        assert _is_rate_limit_error("Error: rate_limit_exceeded") is True
        assert _is_rate_limit_error("HTTP 429 Too Many Requests") is True
        assert _is_rate_limit_error("quota exceeded for project") is True
        assert _is_rate_limit_error("RESOURCE_EXHAUSTED: limit reached") is True

    def test_non_rate_limit_errors(self) -> None:
        """Test non-rate-limit errors return False."""
        assert _is_rate_limit_error("Connection refused") is False
        assert _is_rate_limit_error("Invalid API key") is False
        assert _is_rate_limit_error("Internal server error") is False


# ---------------------------------------------------------------------------
# 7. SSE Formatting Tests
# ---------------------------------------------------------------------------


class TestSSEFormatting:
    """Tests for _format_sse_event."""

    def test_format_basic_event(self) -> None:
        """Test SSE string format."""
        event = DebateStreamEvent(
            event_type=StreamEventType.DEBATE_STARTED,
            data={"mode": "parallel"},
        )
        sse_str = _format_sse_event(event)
        assert sse_str.startswith("event: debate_started\n")
        assert "data: " in sse_str
        assert sse_str.endswith("\n\n")

        # Parse the data payload
        data_line = sse_str.split("data: ", 1)[1].strip()
        parsed = json.loads(data_line)
        assert parsed["event_type"] == "debate_started"
        assert parsed["data"]["mode"] == "parallel"

    def test_format_error_event(self) -> None:
        """Test SSE error event format."""
        event = DebateStreamEvent(
            event_type=StreamEventType.ERROR,
            data={"error": "timeout", "detail": "Timed out."},
        )
        sse_str = _format_sse_event(event)
        assert "event: error" in sse_str


# ---------------------------------------------------------------------------
# 8. API Endpoint Integration Tests
# ---------------------------------------------------------------------------


class TestDebateRunEndpoint:
    """Tests for POST /debate/run."""

    @patch("routers.debate._execute_debate_async")
    def test_run_success(self, mock_execute: AsyncMock) -> None:
        """Test successful debate execution."""
        mock_state: dict[str, Any] = {
            "current_round": 3,
            "max_rounds": 3,
            "transcript": [
                {
                    "agent_id": "cost_optimist",
                    "round_number": 1,
                    "content": "Reduce compute costs by using spot instances.",
                    "is_valid": True,
                },
            ],
            "is_complete": True,
            "error": None,
        }
        mock_execute.return_value = mock_state

        response = client.post(
            "/debate/run",
            json={
                "description": "A three-tier web application with an API gateway and database",
                "max_rounds": 3,
            },
        )

        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "completed"
        assert data["total_rounds"] == 3
        assert len(data["transcript"]) == 1
        assert data["transcript"][0]["agent_id"] == "cost_optimist"

    @patch("routers.debate._execute_debate_async")
    def test_run_timeout(self, mock_execute: AsyncMock) -> None:
        """Test timeout handling on debate execution."""
        mock_execute.side_effect = TimeoutError("Timed out")

        response = client.post(
            "/debate/run",
            json={
                "description": "A complex microservices architecture with 20 services",
            },
        )

        assert response.status_code == 408
        data = response.json()
        assert "timed out" in data["detail"].lower()

    @patch("routers.debate._execute_debate_async")
    def test_run_rate_limit(self, mock_execute: AsyncMock) -> None:
        """Test rate limit error handling."""
        mock_execute.side_effect = RuntimeError("HTTP 429 Too Many Requests")

        response = client.post(
            "/debate/run",
            json={
                "description": "A serverless architecture with Lambda and DynamoDB",
            },
        )

        assert response.status_code == 429
        data = response.json()
        assert "rate limit" in data["detail"].lower()

    @patch("routers.debate._execute_debate_async")
    def test_run_internal_error(self, mock_execute: AsyncMock) -> None:
        """Test generic internal error handling."""
        mock_execute.side_effect = RuntimeError("Unexpected crash in graph execution")

        response = client.post(
            "/debate/run",
            json={
                "description": "A simple monolithic application with a PostgreSQL backend",
            },
        )

        assert response.status_code == 500
        data = response.json()
        assert "Unexpected crash" in data["detail"]

    def test_run_validation_error(self) -> None:
        """Test request validation rejects bad input."""
        response = client.post(
            "/debate/run",
            json={
                "description": "short",
            },
        )
        assert response.status_code == 422

    def test_run_missing_description(self) -> None:
        """Test request validation requires description."""
        response = client.post(
            "/debate/run",
            json={},
        )
        assert response.status_code == 422


class TestDebateStreamEndpoint:
    """Tests for POST /debate/stream."""

    @patch("routers.debate._execute_debate_with_streaming")
    def test_stream_success(self, mock_execute: AsyncMock) -> None:
        """Test successful SSE streaming."""
        mock_state: dict[str, Any] = {
            "current_round": 2,
            "max_rounds": 2,
            "transcript": [
                {
                    "agent_id": "cost_optimist",
                    "round_number": 1,
                    "content": "Use reserved instances for predictable workloads.",
                    "is_valid": True,
                },
            ],
            "is_complete": True,
            "error": None,
        }
        mock_execute.return_value = mock_state

        response = client.post(
            "/debate/stream",
            json={
                "description": "A Kubernetes-based microservices platform with Istio mesh",
                "max_rounds": 2,
            },
        )

        assert response.status_code == 200
        assert response.headers["content-type"].startswith("text/event-stream")

        # Parse SSE events from the response body
        body = response.text
        events = _parse_sse_events(body)
        assert len(events) >= 2  # At least debate_started + debate_completed

        # First event should be debate_started
        first_event = events[0]
        assert first_event["event_type"] == "debate_started"

        # Last event should be debate_completed
        last_event = events[-1]
        assert last_event["event_type"] == "debate_completed"

    @patch("routers.debate._execute_debate_with_streaming")
    def test_stream_error_event(self, mock_execute: AsyncMock) -> None:
        """Test SSE error event on failure."""
        mock_execute.side_effect = RuntimeError("Connection lost to Groq API")

        response = client.post(
            "/debate/stream",
            json={
                "description": "A real-time data pipeline with Kafka and Flink processing",
            },
        )

        assert response.status_code == 200  # SSE always returns 200
        body = response.text
        events = _parse_sse_events(body)

        # Should contain an error event
        error_events = [e for e in events if e.get("event_type") == "error"]
        assert len(error_events) >= 1
        assert "Connection lost" in str(error_events[0].get("data", {}))

    def test_stream_validation_error(self) -> None:
        """Test SSE endpoint rejects invalid input."""
        response = client.post(
            "/debate/stream",
            json={
                "description": "bad",
            },
        )
        assert response.status_code == 422


# ---------------------------------------------------------------------------
# Test Utilities
# ---------------------------------------------------------------------------


def _parse_sse_events(body: str) -> list[dict[str, Any]]:
    """Parse SSE event stream body into list of event dicts.

    Args:
        body: Raw SSE response body text.

    Returns:
        List of parsed JSON event payloads.
    """
    events: list[dict[str, Any]] = []
    for block in body.split("\n\n"):
        block = block.strip()
        if not block:
            continue
        for line in block.split("\n"):
            if line.startswith("data: "):
                data_str = line[len("data: ") :]
                try:
                    parsed: dict[str, Any] = json.loads(data_str)
                    events.append(parsed)
                except json.JSONDecodeError:
                    pass
    return events
