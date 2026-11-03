"""
tests/test_groq_client.py

Unit tests for Phase 7 Groq API integration, JSON extraction, and mock generation.
"""

from __future__ import annotations

import os
from unittest.mock import patch

import pytest

from core.agents.groq_client import (
    DEFAULT_GROQ_MODEL,
    GroqConfig,
    GroqDebaterClient,
    clean_and_parse_json,
    generate_mock_debater_output,
)
from models.agent_output import AgentRole, Confidence, DebaterOutput

# ---------------------------------------------------------------------------
# Test GroqConfig
# ---------------------------------------------------------------------------


def test_groq_config_defaults() -> None:
    """Test default values of GroqConfig."""
    config = GroqConfig()
    assert config.api_key is None
    assert config.model == DEFAULT_GROQ_MODEL
    assert config.temperature == 0.2
    assert config.max_tokens == 4096
    assert config.timeout == 30.0
    assert not config.mock_mode


def test_groq_config_from_env_with_placeholder() -> None:
    """Test from_env automatically flags placeholder keys as mock mode."""
    with patch.dict(os.environ, {"GROQ_API_KEY": "your_groq_api_key_here"}):
        config = GroqConfig.from_env()
        assert config.mock_mode is True
        assert config.api_key is None


def test_groq_config_from_env_with_valid_key() -> None:
    """Test from_env accepts a valid custom key."""
    with patch.dict(
        os.environ,
        {"GROQ_API_KEY": "gsk_valid_key_1234567890", "GROQ_MODEL": "llama-3.1-8b-instant"},
    ):
        config = GroqConfig.from_env()
        assert config.api_key == "gsk_valid_key_1234567890"
        assert config.model == "llama-3.1-8b-instant"
        assert not config.mock_mode


# ---------------------------------------------------------------------------
# Test clean_and_parse_json
# ---------------------------------------------------------------------------


def test_clean_and_parse_json_plain() -> None:
    """Test parsing standard JSON string."""
    raw = '{"key": "value", "num": 42}'
    result = clean_and_parse_json(raw)
    assert result == {"key": "value", "num": 42}


def test_clean_and_parse_json_markdown_fences() -> None:
    """Test extracting JSON wrapped in markdown code fences."""
    raw = """```json
    {
        "agent_id": "cost_optimist",
        "round_number": 1
    }
    ```"""
    result = clean_and_parse_json(raw)
    assert result["agent_id"] == "cost_optimist"
    assert result["round_number"] == 1


def test_clean_and_parse_json_with_preamble() -> None:
    """Test extracting JSON with conversational commentary before and after."""
    raw = (
        "Here is the requested trade-off analysis:\n\n"
        '{"status": "ok", "items": [1, 2, 3]}\n\n'
        "Hope this helps with your design decisions!"
    )
    result = clean_and_parse_json(raw)
    assert result["status"] == "ok"
    assert result["items"] == [1, 2, 3]


def test_clean_and_parse_json_invalid_raises() -> None:
    """Test ValueError raised on malformed content."""
    with pytest.raises(ValueError, match="No valid JSON object found"):
        clean_and_parse_json("This is pure text with no braces.")


def test_clean_and_parse_json_missing_comma_between_objects() -> None:
    """Test repairing JSON missing comma between array objects (Gemini/Groq pathology)."""
    raw = """{
      "recommended_architecture": "A cloud-native microservice",
      "trade_off_matrix": [
        {
          "decision": "Task 1",
          "cost_score": 88.0
        }
        {
          "decision": "Task 2",
          "cost_score": 90.0
        }
      ]
    }"""
    result = clean_and_parse_json(raw)
    assert result["recommended_architecture"] == "A cloud-native microservice"
    assert len(result["trade_off_matrix"]) == 2
    assert result["trade_off_matrix"][1]["decision"] == "Task 2"


def test_clean_and_parse_json_missing_comma_between_properties() -> None:
    """Test repairing JSON missing comma between key-value pairs."""
    raw = """{
      "key1": "value1"
      "key2": "value2",
      "key3": 42
      "key4": true
    }"""
    result = clean_and_parse_json(raw)
    assert result["key1"] == "value1"
    assert result["key2"] == "value2"
    assert result["key3"] == 42
    assert result["key4"] is True


def test_clean_and_parse_json_trailing_comma() -> None:
    """Test repairing JSON with trailing commas before braces/brackets."""
    raw = """{
      "items": [1, 2, 3,],
      "nested": {"key": "val",},
    }"""
    result = clean_and_parse_json(raw)
    assert result["items"] == [1, 2, 3]
    assert result["nested"] == {"key": "val"}


def test_clean_and_parse_json_unescaped_internal_quotes() -> None:
    """Test repairing JSON with unescaped internal quotes inside strings."""
    raw = """{
      "decision": "Deploy "AWS Fargate" containers for compute tier"
    }"""
    result = clean_and_parse_json(raw)
    assert "AWS Fargate" in result["decision"]


def test_clean_and_parse_json_truncated_bracket_balancing() -> None:
    """Test balancing truncated JSON when token limit is reached."""
    raw = """{
      "recommended_architecture": "Distributed architecture",
      "trade_off_matrix": [
        {
          "decision": "Autoscale ECS",
          "cost_score": 85.0
    """
    result = clean_and_parse_json(raw)
    assert result["recommended_architecture"] == "Distributed architecture"
    assert len(result["trade_off_matrix"]) == 1
    assert result["trade_off_matrix"][0]["decision"] == "Autoscale ECS"


def test_clean_and_parse_json_python_literals() -> None:
    """Test repairing Python True/False/None literals into JSON booleans."""
    raw = """{
      "active": True,
      "archived": False,
      "metadata": None
    }"""
    result = clean_and_parse_json(raw)
    assert result["active"] is True
    assert result["archived"] is False
    assert result["metadata"] is None


# ---------------------------------------------------------------------------
# Test generate_mock_debater_output
# ---------------------------------------------------------------------------


@pytest.mark.parametrize(
    "role",
    [AgentRole.COST_OPTIMIST, AgentRole.SECURITY_PARANOID, AgentRole.SCALABILITY_REALIST],
)
def test_mock_debater_output_round_1_validity(role: AgentRole) -> None:
    """Verify round 1 mock outputs satisfy the DebaterOutput Pydantic schema."""
    output = generate_mock_debater_output(
        agent_role=role,
        round_number=1,
        components=["gateway", "service", "db"],
    )
    assert isinstance(output, DebaterOutput)
    assert output.agent_id == role
    assert output.round_number == 1
    assert len(output.proposed_architecture) >= 10
    assert len(output.primary_tradeoff) >= 10
    assert len(output.arguments) >= 1
    assert output.critique_of_opponents == []
    assert output.concessions == []

    # Validate argument structure
    for arg in output.arguments:
        assert len(arg.claim) >= 10
        assert len(arg.evidence) >= 10
        assert arg.confidence in (Confidence.LOW, Confidence.MEDIUM, Confidence.HIGH)


@pytest.mark.parametrize(
    "role",
    [AgentRole.COST_OPTIMIST, AgentRole.SECURITY_PARANOID, AgentRole.SCALABILITY_REALIST],
)
def test_mock_debater_output_round_2_has_critiques(role: AgentRole) -> None:
    """Verify rounds 2+ include opponent critiques and concessions."""
    output = generate_mock_debater_output(
        agent_role=role,
        round_number=2,
        components=["gateway", "service", "db"],
    )
    assert output.round_number == 2
    assert len(output.critique_of_opponents) >= 1
    assert len(output.concessions) >= 1
    assert output.critique_of_opponents[0].target_agent != role.value


# ---------------------------------------------------------------------------
# Test GroqDebaterClient
# ---------------------------------------------------------------------------


def test_groq_client_mock_mode() -> None:
    """Test GroqDebaterClient runs in mock mode when configured."""
    client = GroqDebaterClient(GroqConfig(mock_mode=True))
    assert client.is_mock_mode

    output = client.generate_response_sync(
        prompt="Analyze architecture A -> B[(DB)]",
        agent_role="cost_optimist",
        round_number=1,
    )
    assert isinstance(output, DebaterOutput)
    assert output.agent_id == AgentRole.COST_OPTIMIST
    assert output.round_number == 1


@pytest.mark.asyncio
async def test_groq_client_async_mock_mode() -> None:
    """Test async response generation in mock mode."""
    client = GroqDebaterClient(GroqConfig(mock_mode=True))
    output = await client.generate_response(
        prompt="graph TD\n  A[Frontend] --> B[Backend]",
        agent_role=AgentRole.SECURITY_PARANOID,
        round_number=2,
    )
    assert isinstance(output, DebaterOutput)
    assert output.agent_id == AgentRole.SECURITY_PARANOID
    assert output.round_number == 2
    assert len(output.critique_of_opponents) > 0


def test_groq_client_fallback_on_invalid_key() -> None:
    """Test client gracefully falls back to mock output on API errors."""
    client = GroqDebaterClient(GroqConfig(api_key="gsk_invalid_bogus_key", mock_mode=False))
    output = client.generate_response_sync(
        prompt="Analyze API Gateway and Redis",
        agent_role=AgentRole.SCALABILITY_REALIST,
        round_number=1,
    )
    assert isinstance(output, DebaterOutput)
    assert output.agent_id == AgentRole.SCALABILITY_REALIST
