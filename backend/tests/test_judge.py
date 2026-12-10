"""
tests/test_judge.py

Phase 9 — Unit & Integration Test Suite for The Judge Synthesis Node

Tests:
  - GeminiConfig (defaults, validation, environment loading, mock mode detection)
  - JudgePromptBuilder & Pareto Prompting (Pareto dominance, fluff prohibition)
  - Deterministic Mock Generator (generate_mock_judge_output, Pareto frontiers)
  - GeminiJudgeClient (mock mode, mock fallback, mocked API responses, sync & async)
  - Judge LangGraph Node (judge_node, judge_node_async, create_judge_node)
  - Routed Debate with Judge Synthesis (create_synthesized_debate_graph, runners)
"""

from __future__ import annotations

from typing import Any
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from pydantic import ValidationError

from core.agents.gemini_client import (
    DEFAULT_GEMINI_MODEL,
    GeminiConfig,
    GeminiJudgeClient,
    generate_mock_judge_output,
)
from core.agents.groq_client import GroqConfig, GroqDebaterClient
from core.agents.judge_node import (
    create_async_judge_node,
    create_judge_node,
    format_judge_output_to_content,
    judge_node,
)
from core.agents.judge_persona import (
    JUDGE_SYSTEM_INSTRUCTION,
    JudgePromptBuilder,
    format_rag_context_for_judge,
    format_transcript_for_judge,
)
from core.graphs.debate_graph import create_initial_debate_state
from core.graphs.routing import (
    RoutedDebateGraphBuilder,
    run_routed_debate,
    run_synthesized_debate,
    run_synthesized_debate_async,
)
from models.agent_output import (
    AgentRole,
    JudgeOutput,
    Severity,
)
from models.graph_state import DebateState

# ---------------------------------------------------------------------------
# 1. GeminiConfig Tests
# ---------------------------------------------------------------------------


def test_gemini_config_defaults() -> None:
    """Test default settings for GeminiConfig."""
    config = GeminiConfig()
    assert config.model == DEFAULT_GEMINI_MODEL
    assert config.temperature == 0.1
    assert config.max_tokens == 8192
    assert config.timeout == 60.0
    assert config.api_key is None
    assert config.mock_mode is False


def test_gemini_config_validation() -> None:
    """Test GeminiConfig validation constraints."""
    # Extra field forbidden
    with pytest.raises(ValidationError):
        GeminiConfig(unexpected_field="disallowed")  # pyright: ignore[reportCallIssue]

    # Temperature out of bounds
    with pytest.raises(ValidationError):
        GeminiConfig(temperature=-0.5)

    with pytest.raises(ValidationError):
        GeminiConfig(temperature=2.5)

    # Max tokens out of bounds
    with pytest.raises(ValidationError):
        GeminiConfig(max_tokens=100)


def test_gemini_config_from_env_placeholder(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that placeholder API keys automatically activate mock mode."""
    monkeypatch.setenv("GEMINI_API_KEY", "your_gemini_api_key_here")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-1.5-flash")
    monkeypatch.delenv("MOCK_LLM", raising=False)

    config = GeminiConfig.from_env()
    assert config.mock_mode is True
    assert config.api_key is None
    assert config.model == "gemini-1.5-flash"


def test_gemini_config_from_env_real_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that a valid key preserves mock_mode=False unless MOCK_LLM is set."""
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyRealApiKeyForGeminiProduction")
    monkeypatch.delenv("MOCK_LLM", raising=False)

    config = GeminiConfig.from_env()
    assert config.mock_mode is False
    assert config.api_key == "AIzaSyRealApiKeyForGeminiProduction"


def test_gemini_config_from_env_mock_env(monkeypatch: pytest.MonkeyPatch) -> None:
    """Test that MOCK_LLM=true forces mock mode even with valid key."""
    monkeypatch.setenv("GEMINI_API_KEY", "AIzaSyRealApiKeyForGeminiProduction")
    monkeypatch.setenv("MOCK_LLM", "true")

    config = GeminiConfig.from_env()
    assert config.mock_mode is True


# ---------------------------------------------------------------------------
# 2. JudgePromptBuilder & Pareto Optimization Prompting Tests
# ---------------------------------------------------------------------------


def test_judge_system_instruction_contents() -> None:
    """Verify system instruction mandates Pareto dominance and forbids fluff."""
    instruction = JUDGE_SYSTEM_INSTRUCTION
    assert "Chief System Architecture Judge" in instruction
    assert "PARETO DOMINANCE" in instruction
    assert "pareto_dominant" in instruction
    assert "STRICT PROHIBITION OF CONVERSATIONAL SUMMARIES" in instruction
    assert "MANDATORY TRADEOFF MATRIX & MITIGATIONS" in instruction
    assert "JSON-MODE CONFORMANCE" in instruction


def test_format_transcript_for_judge() -> None:
    """Test chronological grouping and markdown formatting of debate transcript."""
    transcript: list[dict[str, object]] = [
        {
            "agent_id": "cost_optimist",
            "round_number": 1,
            "content": "Use serverless Lambda functions",
            "raw_json": {
                "proposed_architecture": "AWS Lambda + DynamoDB",
                "primary_tradeoff": "Accept cold starts for zero idle spend",
                "arguments": [
                    {
                        "claim": "Autoscaling eliminates idle spend",
                        "evidence": "AWS WAF Cost Pillar",
                        "confidence": "high",
                        "affected_components": ["api", "workers"],
                    }
                ],
                "critique_of_opponents": [],
                "concessions": [],
            },
        },
        {
            "agent_id": "security_paranoid",
            "round_number": 1,
            "content": "Mandate mTLS and SPIFFE/SPIRE",
            "raw_json": {
                "proposed_architecture": "VPC-internal mTLS",
                "primary_tradeoff": "Sacrifice throughput for zero trust",
                "arguments": [
                    {
                        "claim": "Unauthenticated RPCs risk lateral movement",
                        "evidence": "NIST SP 800-207",
                        "confidence": "high",
                        "affected_components": ["api", "db"],
                    }
                ],
                "critique_of_opponents": [
                    {
                        "target_agent": "cost_optimist",
                        "target_claim_summary": "Multi-tenant serverless",
                        "rebuttal": "Multi-tenant kernel vulnerabilities",
                    }
                ],
                "concessions": ["Ephemeral containers reduce rootkit windows"],
            },
        },
    ]

    formatted = format_transcript_for_judge(transcript)
    assert "### DEBATE ROUND 1" in formatted
    assert "#### Agent: [COST_OPTIMIST] (Round 1)" in formatted
    assert "AWS Lambda + DynamoDB" in formatted
    assert "Autoscaling eliminates idle spend" in formatted
    assert "#### Agent: [SECURITY_PARANOID] (Round 1)" in formatted
    assert "Target [cost_optimist]: Multi-tenant kernel vulnerabilities" in formatted
    assert "Ephemeral containers reduce rootkit windows" in formatted


def test_format_rag_context_for_judge() -> None:
    """Test formatting of RAG context snippets."""
    rag_context: list[dict[str, object]] = [
        {
            "source_document": "aws-well-architected-cost-optimization.md",
            "chunk_text": "Right-sizing compute instances can reduce spend by up to 40%.",
            "relevance_score": 0.88,
        }
    ]
    formatted = format_rag_context_for_judge(rag_context)
    assert "aws-well-architected-cost-optimization.md" in formatted
    assert "Right-sizing compute instances" in formatted
    assert "relevance: 0.88" in formatted


def test_build_judge_prompt_complete() -> None:
    """Test full prompt construction via JudgePromptBuilder."""
    builder = JudgePromptBuilder()
    prompt = builder.build_prompt(
        architecture_description="Global payments platform with SQS, ECS, and Aurora Postgres",
        transcript=[
            {
                "agent_id": "cost_optimist",
                "round_number": 1,
                "content": "Consolidate to Fargate",
            }
        ],
        rag_context=[
            {
                "source_document": "waf-reliability.md",
                "chunk_text": "Queue decoupling absorbs spikes.",
                "relevance_score": 0.91,
            }
        ],
        architecture_graph={
            "nodes": [{"id": "api"}, {"id": "db"}],
            "edges": [{"source": "api", "target": "db"}],
        },
        active_agents=["cost_optimist", "security_paranoid", "scalability_realist"],
    )

    assert "Global payments platform with SQS, ECS, and Aurora Postgres" in prompt
    assert "Component Nodes (2)" in prompt
    assert "cost_optimist, security_paranoid, scalability_realist" in prompt
    assert "waf-reliability.md" in prompt
    assert "Consolidate to Fargate" in prompt
    assert "SYNTHESIS MANDATE" in prompt
    assert '"trade_off_matrix": [' in prompt


# ---------------------------------------------------------------------------
# 3. Deterministic Mock Generator Tests
# ---------------------------------------------------------------------------


def test_generate_mock_judge_output_validity() -> None:
    """Test that generate_mock_judge_output satisfies the strict JudgeOutput schema."""
    output = generate_mock_judge_output(
        description="E-commerce order system with Kafka, Redis, and Aurora"
    )

    assert isinstance(output, JudgeOutput)
    assert len(output.recommended_architecture) >= 20
    assert len(output.trade_off_matrix) >= 4
    assert len(output.sacrificed_metrics) >= 1
    assert len(output.mandatory_mitigations) >= 1
    assert len(output.consensus_points) >= 1
    assert len(output.unresolved_tensions) >= 1
    assert len(output.debate_summary) >= 20


def test_generate_mock_judge_output_pareto_dominance() -> None:
    """Verify mock output contains Pareto-dominant decisions and deliberate sacrifices."""
    output = generate_mock_judge_output("Distributed microservice application")

    dominant_decisions = [r for r in output.trade_off_matrix if r.pareto_dominant]
    non_dominant_decisions = [r for r in output.trade_off_matrix if not r.pareto_dominant]

    # Must contain both to reflect genuine Pareto analysis
    assert len(dominant_decisions) >= 1
    assert len(non_dominant_decisions) >= 1

    # Check that non-dominant decisions have corresponding sacrifices
    assert len(output.sacrificed_metrics) >= len(non_dominant_decisions)

    # Check that every mitigation references an architectural decision
    matrix_decisions = {r.decision for r in output.trade_off_matrix}
    for mit in output.mandatory_mitigations:
        assert mit.decision_ref in matrix_decisions
        assert len(mit.action) >= 10
        assert isinstance(mit.priority, Severity)


def test_generate_mock_judge_output_contextual_adaptation() -> None:
    """Verify mock output incorporates keywords from input description."""
    output = generate_mock_judge_output(
        description="Financial transaction engine with payment-service and auth-service"
    )
    # Recommended architecture should mention relevant components or context
    assert "Ingress" in output.recommended_architecture
    assert "Data & Caching" in output.recommended_architecture


# ---------------------------------------------------------------------------
# 4. GeminiJudgeClient Tests
# ---------------------------------------------------------------------------


def test_gemini_client_mock_mode_sync() -> None:
    """Test synchronous synthesis in mock mode."""
    client = GeminiJudgeClient(GeminiConfig(mock_mode=True))
    assert client.is_mock_mode is True

    output = client.synthesize_sync(
        prompt="Synthesize Pareto matrix",
        architecture_description="Test architecture",
    )
    assert isinstance(output, JudgeOutput)
    assert len(output.trade_off_matrix) >= 1


@pytest.mark.asyncio
async def test_gemini_client_mock_mode_async() -> None:
    """Test asynchronous synthesis in mock mode."""
    client = GeminiJudgeClient(GeminiConfig(mock_mode=True))
    assert client.is_mock_mode is True

    output = await client.synthesize(
        prompt="Synthesize Pareto matrix",
        architecture_description="Test architecture",
    )
    assert isinstance(output, JudgeOutput)
    assert len(output.trade_off_matrix) >= 1


def test_gemini_client_mock_fallback_on_api_error_sync() -> None:
    """Test that sync client falls back to mock output if Gemini API raises an exception."""
    config = GeminiConfig(api_key="AIzaFakeKeyTestingFallback", mock_mode=False)
    client = GeminiJudgeClient(config)

    with patch("google.generativeai.GenerativeModel") as mock_model_cls:
        mock_instance = MagicMock()
        mock_instance.generate_content.side_effect = RuntimeError("Gemini Quota Exceeded 429")
        mock_model_cls.return_value = mock_instance

        output = client.synthesize_sync(
            prompt="Synthesize",
            architecture_description="Resilient app",
        )
        assert isinstance(output, JudgeOutput)
        assert len(output.trade_off_matrix) >= 1


@pytest.mark.asyncio
async def test_gemini_client_mock_fallback_on_api_error_async() -> None:
    """Test that async client falls back to mock output if Gemini API raises an exception."""
    config = GeminiConfig(api_key="AIzaFakeKeyTestingFallback", mock_mode=False)
    client = GeminiJudgeClient(config)

    with patch("google.generativeai.GenerativeModel") as mock_model_cls:
        mock_instance = MagicMock()
        mock_instance.generate_content_async = AsyncMock(
            side_effect=TimeoutError("Request timed out")
        )
        mock_model_cls.return_value = mock_instance

        output = await client.synthesize(
            prompt="Synthesize",
            architecture_description="Resilient app",
        )
        assert isinstance(output, JudgeOutput)
        assert len(output.trade_off_matrix) >= 1


def test_gemini_client_successful_api_response_sync() -> None:
    """Test successful API call parsing valid JSON from Gemini."""
    config = GeminiConfig(api_key="AIzaValidTestKey", mock_mode=False)
    client = GeminiJudgeClient(config)

    mock_json = """
    {
      "recommended_architecture": "Synthesized architecture with Pareto-optimal configuration.",
      "trade_off_matrix": [
        {
          "decision": "Use Fargate with provisioned concurrency",
          "cost_impact": "-30% idle spend",
          "security_impact": "Isolated task definitions",
          "scalability_impact": "+10x burst handling",
          "risk_severity": "low",
          "pareto_dominant": true
        }
      ],
      "sacrificed_metrics": ["Latency: 50ms cold start window"],
      "mandatory_mitigations": [
        {
          "decision_ref": "Use Fargate with provisioned concurrency",
          "action": "Maintain 2 warm tasks minimum",
          "priority": "medium",
          "owner_suggestion": "DevOps"
        }
      ],
      "consensus_points": ["TLS 1.3 is mandatory"],
      "unresolved_tensions": ["Serverless vs dedicated compute SLA"],
      "debate_summary": "Debate converged on autoscaling compute."
    }
    """

    with patch("google.generativeai.GenerativeModel") as mock_model_cls:
        mock_instance = MagicMock()
        mock_resp = MagicMock()
        mock_resp.text = mock_json
        mock_instance.generate_content.return_value = mock_resp
        mock_model_cls.return_value = mock_instance

        output = client.synthesize_sync(prompt="Synthesize")
        assert isinstance(output, JudgeOutput)
        assert output.trade_off_matrix[0].decision == "Use Fargate with provisioned concurrency"
        assert output.trade_off_matrix[0].pareto_dominant is True


@pytest.mark.asyncio
async def test_gemini_client_recovers_from_syntax_errors_async() -> None:
    """Test that Gemini API async call recovers from syntax errors and extra fields."""
    config = GeminiConfig(api_key="AIzaValidTestKey", mock_mode=False)
    client = GeminiJudgeClient(config)

    # Missing comma between items, uppercase LOW risk_severity, extra hallucinated keys
    imperfect_gemini_json = """
    {
      "recommended_architecture": "A cloud-native architecture using AWS Fargate.",
      "trade_off_matrix": [
        {
          "decision": "Deploy Fargate containers behind AWS WAF and Application Load Balancer",
          "cost_impact": "+15% baseline compute cost",
          "security_impact": "Enforces TLS 1.3 and WAF inspection",
          "scalability_impact": "Autoscales to 10x peak",
          "risk_severity": "LOW",
          "pareto_dominant": true,
          "cost_score": 85.0,
          "security_score": 92.0,
          "scalability_score": 90.0,
          "hallucinated_extra_key": "some value"
        }
        {
          "decision": "Multi-AZ ElastiCache Redis cluster for session cache",
          "cost_impact": "+$180/mo",
          "security_impact": "VPC private subnet with encryption at rest",
          "scalability_impact": "Absorbs 85% of read queries",
          "risk_severity": "MEDIUM",
          "pareto_dominant": false,
          "cost_score": 65.0,
          "security_score": 80.0,
          "scalability_score": 95.0
        }
      ],
      "sacrificed_metrics": [
        "Conceded baseline cost for multi-AZ Redis"
        "Conceded latency overhead for deep packet inspection"
      ],
      "mandatory_mitigations": [
        {
          "decision_ref": "Multi-AZ ElastiCache Redis cluster for session cache",
          "action": "Configure eviction policy to volatile-lru with strict TTL",
          "priority": "HIGH",
          "owner_suggestion": "Database Team"
        }
      ],
      "consensus_points": ["All debaters agree zero-trust network isolation is mandatory"],
      "unresolved_tensions": ["Cost vs Security on dedicated HSM appliances"],
      "debate_summary": "The debate converged on serverless containers with managed Redis caching.",
      "extra_root_commentary": "I recommend proceeding with this architecture."
    }
    """

    with patch("google.generativeai.GenerativeModel") as mock_model_cls:
        mock_instance = MagicMock()
        mock_resp = MagicMock()
        mock_resp.text = imperfect_gemini_json
        mock_instance.generate_content_async = AsyncMock(return_value=mock_resp)
        mock_model_cls.return_value = mock_instance

        output = await client.synthesize(
            prompt="Synthesize",
            architecture_description="Patient records system",
        )
        assert isinstance(output, JudgeOutput)
        # Verify it came from the real LLM output, NOT the mock fallback!
        assert "AWS Fargate" in output.recommended_architecture
        assert len(output.trade_off_matrix) == 2
        assert output.trade_off_matrix[0].risk_severity == Severity.LOW
        assert output.trade_off_matrix[1].risk_severity == Severity.MEDIUM
        assert len(output.sacrificed_metrics) == 2
        assert output.mandatory_mitigations[0].priority == Severity.HIGH


@pytest.mark.asyncio
async def test_gemini_client_backfills_omitted_impact_fields_async() -> None:
    """Test recovery when Gemini omits cost_impact or scalability_impact in trade_off_matrix."""
    config = GeminiConfig(api_key="AIzaValidTestKey", mock_mode=False)
    client = GeminiJudgeClient(config)

    partial_gemini_json = """
    {
      "recommended_architecture": "Consolidate microservices behind WAF and ECS autoscaling.",
      "trade_off_matrix": [
        {
          "decision": "Consolidate compute tiers into autoscaled ECS services",
          "security_impact": "Scoped IAM roles per task",
          "risk_severity": "low",
          "pareto_dominant": true,
          "cost_score": 88.0,
          "security_score": 85.0,
          "scalability_score": 90.0
        },
        {
          "decision": "Implement Kubernetes HPA with Redis read-through cache",
          "security_impact": "Private subnet isolation with TLS",
          "risk_severity": "medium",
          "pareto_dominant": false,
          "security_score": 90.0
        },
        {
          "decision": "Deploy AWS WAF at the API Gateway perimeter",
          "security_impact": "Blocks OWASP Top 10 and volumetric floods",
          "risk_severity": "low",
          "pareto_dominant": true,
          "cost_score": 82.0,
          "security_score": 95.0,
          "scalability_score": 88.0
        }
      ],
      "sacrificed_metrics": ["Baseline spend for WAF and Redis"],
      "mandatory_mitigations": [
        {
          "decision_ref": "Implement Kubernetes HPA with Redis read-through cache",
          "action": "Configure volatile-lru eviction and cache TTL alerts",
          "priority": "high",
          "owner_suggestion": null
        }
      ],
      "consensus_points": ["Zero-trust perimeter required"],
      "unresolved_tensions": ["HSM hardware cost vs compliance"],
      "debate_summary": "Debate converged on autoscaled services with perimeter WAF."
    }
    """

    with patch("google.generativeai.GenerativeModel") as mock_model_cls:
        mock_instance = MagicMock()
        mock_resp = MagicMock()
        mock_resp.text = partial_gemini_json
        mock_instance.generate_content_async = AsyncMock(return_value=mock_resp)
        mock_model_cls.return_value = mock_instance

        output = await client.synthesize(
            prompt="Synthesize",
            architecture_description="Distributed payments platform",
        )
        assert isinstance(output, JudgeOutput)
        assert "Consolidate microservices" in output.recommended_architecture
        assert len(output.trade_off_matrix) == 3
        assert output.trade_off_matrix[0].cost_impact == "Cost score: 88/100"
        assert output.trade_off_matrix[0].scalability_impact == "Scalability score: 90/100"
        assert "not explicitly quantified" in output.trade_off_matrix[1].cost_impact
        assert output.mandatory_mitigations[0].owner_suggestion == ""


def test_gemini_response_schema_preserves_required_fields() -> None:
    """Verify _JUDGE_RESPONSE_SCHEMA retains required constraints in google.generativeai."""
    from google.generativeai.types import generation_types

    from core.agents.gemini_client import (
        _JUDGE_RESPONSE_SCHEMA,  # pyright: ignore[reportPrivateUsage]
    )

    gen_types: Any = generation_types
    cfg: Any = gen_types.to_generation_config_dict(
        {
            "response_schema": _JUDGE_RESPONSE_SCHEMA,
            "response_mime_type": "application/json",
        }
    )
    proto_schema: Any = cfg["response_schema"]
    assert "trade_off_matrix" in proto_schema.required
    matrix_item_schema: Any = proto_schema.properties["trade_off_matrix"].items
    assert "cost_impact" in matrix_item_schema.required
    assert "security_impact" in matrix_item_schema.required
    assert "scalability_impact" in matrix_item_schema.required


# ---------------------------------------------------------------------------
# 5. Judge LangGraph Node Tests
# ---------------------------------------------------------------------------


def test_format_judge_output_to_content() -> None:
    """Test formatting JudgeOutput into markdown transcript."""
    output = generate_mock_judge_output("Test System")
    content = format_judge_output_to_content(output)

    assert "## FINAL PARETO-OPTIMAL ARCHITECTURE SYNTHESIS" in content
    assert "### Recommended Architecture:" in content
    assert "### Trade-Off Matrix (Pareto Analysis):" in content
    assert "| Decision | Cost | Security | Scalability |" in content
    assert "### Sacrificed Dimensions" in content
    assert "### Mandatory Remediation Actions (Mitigations):" in content
    assert "### Consensus Points" in content
    assert "### Unresolved Tensions" in content


def test_create_judge_node_sync() -> None:
    """Test synchronous judge_node execution updates state."""
    mock_client = GeminiJudgeClient(GeminiConfig(mock_mode=True))
    node_fn = create_judge_node(mock_client)

    state: DebateState = {
        "input_description": "Inventory management API with MySQL and Redis",
        "current_round": 2,
        "max_rounds": 2,
        "is_complete": False,
        "active_agents": ["cost_optimist", "security_paranoid"],
        "rag_context": [],
        "transcript": [
            {
                "agent_id": "cost_optimist",
                "round_number": 1,
                "content": "Argument 1",
            }
        ],
    }

    result = node_fn(state)

    assert result["is_complete"] is True
    assert "final_matrix" in result
    final_matrix: Any = result["final_matrix"]
    assert isinstance(final_matrix, dict)
    assert "recommended_architecture" in final_matrix
    assert "trade_off_matrix" in final_matrix

    # Verify transcript entry
    raw_updates = result.get("transcript")
    assert isinstance(raw_updates, list)
    transcript_updates: list[dict[str, object]] = list(raw_updates)  # pyright: ignore[reportUnknownArgumentType]
    assert len(transcript_updates) == 1
    judge_msg: dict[str, object] = transcript_updates[0]
    assert judge_msg["agent_id"] == AgentRole.JUDGE.value
    assert judge_msg["round_number"] == 2
    assert "FINAL PARETO-OPTIMAL ARCHITECTURE" in str(judge_msg.get("content", ""))


@pytest.mark.asyncio
async def test_create_async_judge_node() -> None:
    """Test asynchronous judge_node execution updates state."""
    mock_client = GeminiJudgeClient(GeminiConfig(mock_mode=True))
    node_fn = create_async_judge_node(mock_client)

    state: DebateState = {
        "input_description": "Streaming telemetry pipeline with Kafka and ClickHouse",
        "current_round": 3,
        "max_rounds": 3,
        "is_complete": False,
        "active_agents": ["cost_optimist", "scalability_realist"],
        "rag_context": [],
        "transcript": [],
    }

    result = await node_fn(state)

    assert result["is_complete"] is True
    assert "final_matrix" in result
    assert isinstance(result["final_matrix"], dict)
    assert len(result["transcript"]) == 1
    assert result["transcript"][0]["agent_id"] == "judge"


def test_judge_node_bypass_on_fatal_error() -> None:
    """Test that judge_node gracefully terminates without crashing if state has fatal error."""
    state: DebateState = {
        "error": "Fatal connection timeout to LLM provider",
        "transcript": [],
    }
    result = judge_node(state)
    assert result.get("is_complete") is True
    assert "final_matrix" not in result


# ---------------------------------------------------------------------------
# 6. Graph Integration Tests (Multi-Round Debate + Judge Synthesis)
# ---------------------------------------------------------------------------


def test_routed_debate_builder_with_judge_node() -> None:
    """Test that RoutedDebateGraphBuilder correctly registers and wires the Judge node."""
    mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
    mock_gemini = GeminiJudgeClient(GeminiConfig(mock_mode=True))

    builder = RoutedDebateGraphBuilder(
        llm_client=mock_groq,
        judge_client=mock_gemini,
        include_judge=True,
    )
    builder.register_nodes()
    builder.wire_routed_topology(mode="parallel")
    compiled = builder.compile()

    assert compiled is not None


def test_run_synthesized_debate_end_to_end_parallel() -> None:
    """
    Test full multi-round parallel debate culminating in Judge synthesis.

    Runs 2 rounds of debate:
      - Round 1: context_injection -> 3 debaters -> validation -> increment_round
      - Round 2: context_injection -> 3 debaters -> validation -> judge -> END
    Total transcript: 3 debaters * 2 rounds + 1 Judge message = 7 messages.
    Final state:
      - current_round: 2
      - is_complete: True
      - final_matrix: populated conforming to JudgeOutput
    """
    mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
    mock_gemini = GeminiJudgeClient(GeminiConfig(mock_mode=True))

    initial_state = create_initial_debate_state(
        description="E-commerce payment gateway with Stripe integration and DynamoDB",
        input_format="text",
        max_rounds=2,
    )

    final_state = run_synthesized_debate(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_groq,
        judge_client=mock_gemini,
    )

    assert final_state.get("is_complete") is True
    assert final_state.get("current_round") == 2

    final_matrix = final_state.get("final_matrix")
    assert final_matrix is not None
    assert isinstance(final_matrix, dict)
    judge_output = JudgeOutput.model_validate(final_matrix)
    assert len(judge_output.trade_off_matrix) >= 3

    transcript = final_state.get("transcript") or []
    # 6 debater entries (3 agents x 2 rounds) + 1 judge synthesis entry
    assert len(transcript) == 7

    judge_entry = transcript[-1]
    assert judge_entry["agent_id"] == "judge"
    assert "FINAL PARETO-OPTIMAL ARCHITECTURE SYNTHESIS" in str(judge_entry.get("content", ""))


def test_run_synthesized_debate_end_to_end_sequential() -> None:
    """Test full sequential debate culminating in Judge synthesis."""
    mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
    mock_gemini = GeminiJudgeClient(GeminiConfig(mock_mode=True))

    initial_state = create_initial_debate_state(
        description="Health-tech HIPAA compliant patient records system with KMS and PostgreSQL",
        input_format="text",
        max_rounds=1,
    )

    final_state = run_synthesized_debate(
        initial_state=initial_state,
        mode="sequential",
        llm_client=mock_groq,
        judge_client=mock_gemini,
    )

    assert final_state.get("is_complete") is True
    assert final_state.get("current_round") == 1

    transcript = final_state.get("transcript") or []
    # 3 debaters (round 1) + 1 judge entry = 4 messages
    assert len(transcript) == 4
    assert transcript[-1]["agent_id"] == "judge"

    final_matrix = final_state.get("final_matrix")
    assert final_matrix is not None
    assert isinstance(final_matrix, dict)
    matrix_rows = final_matrix.get("trade_off_matrix")
    assert isinstance(matrix_rows, list)
    rows_list: list[object] = list(matrix_rows)  # pyright: ignore[reportUnknownArgumentType]
    assert len(rows_list) >= 1


@pytest.mark.asyncio
async def test_run_synthesized_debate_async_end_to_end() -> None:
    """Test asynchronous multi-round debate culminating in Judge synthesis."""
    mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
    mock_gemini = GeminiJudgeClient(GeminiConfig(mock_mode=True))

    initial_state = create_initial_debate_state(
        description="IoT sensor ingestion pipeline with MQTT, Kafka, and TimescaleDB",
        input_format="text",
        max_rounds=2,
    )

    final_state = await run_synthesized_debate_async(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_groq,
        judge_client=mock_gemini,
    )

    assert final_state.get("is_complete") is True
    assert final_state.get("current_round") == 2

    final_matrix = final_state.get("final_matrix")
    assert final_matrix is not None
    assert isinstance(final_matrix, dict)
    assert "trade_off_matrix" in final_matrix

    transcript = final_state.get("transcript") or []
    assert len(transcript) == 7
    assert transcript[-1]["agent_id"] == "judge"


def test_backward_compatibility_run_routed_debate_without_judge() -> None:
    """Ensure that calling run_routed_debate without include_judge preserves Phase 8 behavior."""
    mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Simple blog platform with SQLite",
        max_rounds=1,
    )

    final_state = run_routed_debate(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_groq,
        include_judge=False,
    )

    # Transcript should only contain 3 debater entries, NO judge entry
    transcript = final_state.get("transcript") or []
    assert len(transcript) == 3
    for msg in transcript:
        assert msg["agent_id"] != "judge"
    assert "final_matrix" not in final_state
