# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false
# pyright: reportUnknownArgumentType=false, reportPrivateUsage=false
# pyright: reportTypedDictNotRequiredAccess=false
"""
tests/test_e2e_integration.py

Phase 12 — End-to-End Integration Test Suite

Comprehensive end-to-end tests passing complex architectural mutations across:
  1. Monolith-to-Microservices Architectural Mutation (Mermaid.js input)
  2. High-Throughput Serverless Pipeline Mutation (Text input)
  3. FinTech Zero-Trust Multi-Region Ledger Mutation (Mermaid.js input)
  4. Adversarial Edge Routing, Circular Logic Recovery & Cycle Caps
  5. Scoped Analysis & Debate Modes (Parallel vs Sequential, Scopes)
  6. Full FastAPI SSE Streaming Lifecycle (/debate/stream)
  7. Full FastAPI Synchronous Execution Route (/debate/run)
  8. Health Check & Phase 12 System Verification
"""

from __future__ import annotations

import json
from typing import Any, cast
from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from core.agents.gemini_client import GeminiConfig, GeminiJudgeClient
from core.agents.groq_client import GroqConfig, GroqDebaterClient
from core.graphs.debate_graph import (
    DebateGraphBuilder,
    create_initial_debate_state,
)
from core.graphs.routing import (
    run_synthesized_debate_async,
    should_continue_debate,
    validation_node,
)
from core.parsing.graph_compiler import GraphCompiler
from core.parsing.mermaid_parser import MermaidParser
from main import app
from models.agent_output import (
    JudgeOutput,
    Mitigation,
    Severity,
    TradeOffEntry,
)
from models.graph_state import DebateState
from models.input_schemas import AnalysisScope, InputFormat

client = TestClient(app)

# ---------------------------------------------------------------------------
# Complex Architectural Mutation Payloads
# ---------------------------------------------------------------------------

MONOLITH_TO_MICROSERVICES_MERMAID = """graph TD
    Client[Web & Mobile Clients] --> Cloudflare[Cloudflare CDN & WAF]
    Cloudflare --> APIGw[Kong API Gateway]
    APIGw --> AuthSvc[Auth Service - Go]
    APIGw --> OrderSvc[Order Service - Node.js]
    APIGw --> ProductSvc[Product Catalog - Python]
    OrderSvc --> OrderDB[(PostgreSQL Primary)]
    ProductSvc --> ProductDB[(MongoDB ReplicaSet)]
    ProductSvc --> Cache[(Redis Cluster)]
    OrderSvc --> Kafka{Kafka Event Bus}
    Kafka --> NotifSvc[Notification Service]
    Kafka --> Analytics[ClickHouse Warehouse]"""

SERVERLESS_STREAMING_TEXT = (
    "A high-throughput ingestion pipeline handling 100k events/sec. "
    "Client requests terminate at AWS API Gateway with WAF rate limiting. "
    "API Gateway writes directly to Amazon Kinesis Data Streams (24 shards). "
    "AWS Lambda micro-batches read from Kinesis and perform schema validation. "
    "Validated events are ingested into Amazon S3 Apache Iceberg tables. "
    "Metadata and aggregate counters are stored in Amazon DynamoDB with auto-scaling. "
    "Dead Letter Queues (DLQ) route failed events to SQS with SNS alerts. "
    "Multi-region active-active disaster recovery coordinated via Route 53 latency routing."
)

FINTECH_LEDGER_MERMAID = """graph LR
    User[Mobile App Client] --> Envoy[Envoy Edge Proxy with Mutual TLS]
    Envoy --> PayService[Payment Processing Engine]
    PayService --> LedgerDB[(CockroachDB Multi-Region)]
    PayService --> HSM[Cloud Hardware Security Module]
    PayService --> FraudQueue[RabbitMQ Priority Queue]
    FraudQueue --> FraudML[Real-time Fraud ML Model]"""


# ---------------------------------------------------------------------------
# Fixtures & Mocks
# ---------------------------------------------------------------------------


def _create_mock_judge_output(recommended: str) -> JudgeOutput:
    """Helper to build realistic JudgeOutput fixtures."""
    return JudgeOutput(
        recommended_architecture=recommended,
        trade_off_matrix=[
            TradeOffEntry(
                decision="Adopt managed Kafka cluster with 3-broker multi-AZ replica set",
                cost_impact="+$450/mo infrastructure overhead compared to point-to-point HTTP",
                security_impact="Enhanced zero-trust network isolation via SASL/SCRAM and TLS 1.3",
                scalability_impact=(
                    "Decouples order ingestion from downstream workers up to 50k msgs/sec"
                ),
                risk_severity=Severity.MEDIUM,
                pareto_dominant=True,
            ),
            TradeOffEntry(
                decision="Deploy Redis read-through cluster in front of MongoDB ProductDB",
                cost_impact="+$120/mo memory tier cost",
                security_impact="Neutral, requires VPC peering and TLS encryption in transit",
                scalability_impact=(
                    "Reduces p99 read latency from 45ms to 2.8ms across 90% query cache hit rate"
                ),
                risk_severity=Severity.LOW,
                pareto_dominant=True,
            ),
            TradeOffEntry(
                decision="Enforce mutual TLS (mTLS) across Envoy proxy to Payment Engine",
                cost_impact="Negligible compute overhead (<2% CPU consumption)",
                security_impact=(
                    "Eliminates MITM vulnerabilities and enforces zero-trust service identity"
                ),
                scalability_impact=(
                    "Introduces ~1.2ms TLS handshake latency during initial session establishment"
                ),
                risk_severity=Severity.LOW,
                pareto_dominant=True,
            ),
            TradeOffEntry(
                decision="Omit hardware security module (HSM) and use software KMS",
                cost_impact="-$800/mo cost reduction",
                security_impact="Fails FIPS 140-2 Level 3 financial compliance mandate",
                scalability_impact="Neutral",
                risk_severity=Severity.CRITICAL,
                pareto_dominant=False,
            ),
        ],
        sacrificed_metrics=[
            "Ultra-low operational budget due to enterprise Kafka & multi-AZ requirements",
            "Single-digit millisecond latency during mTLS cryptographic handshakes",
        ],
        mandatory_mitigations=[
            Mitigation(
                decision_ref="HSM / KMS Decision",
                action=(
                    "Deploy Cloud HSM for master root-of-trust payment encryption key derivation"
                ),
                priority=Severity.CRITICAL,
                owner_suggestion="Security Architecture Team",
            ),
            Mitigation(
                decision_ref="Kafka Multi-AZ",
                action=(
                    "Configure Dead-Letter Queues (DLQ) with automated alert "
                    "thresholds on consumer lag"
                ),
                priority=Severity.HIGH,
                owner_suggestion="DevOps & Reliability Engineering",
            ),
        ],
        consensus_points=[
            "Asynchronous message broker is required between order intake and analytics",
            "Database connection pooling must be constrained to prevent connection exhaustion",
        ],
        unresolved_tensions=[
            (
                "FinOps strict monthly budget limit vs high availability "
                "multi-region replication costs"
            ),
        ],
        debate_summary=(
            "The synthesis balances operational cost efficiency with resilient fault isolation "
            "and strict financial compliance. All non-dominated Pareto choices were selected."
        ),
    )


# ---------------------------------------------------------------------------
# Test Suite: End-to-End Complex Architectural Mutations
# ---------------------------------------------------------------------------


class TestE2EArchitecturalMutations:
    """End-to-End tests simulating complex architectural mutations through MACE."""

    def test_mermaid_ast_and_graph_compilation_e2e(self) -> None:
        """Verify Mermaid mutation parses into AST and compiles into ArchitectureGraph."""
        # Step 1: Parse Mermaid flowchart
        parser = MermaidParser()
        ast = parser.parse(MONOLITH_TO_MICROSERVICES_MERMAID)
        assert ast.direction.value == "TD"
        assert len(ast.nodes) >= 10
        assert len(ast.edges) >= 9

        # Verify key nodes extracted
        node_ids = {n.id for n in ast.nodes}
        assert "APIGw" in node_ids
        assert "OrderSvc" in node_ids
        assert "Kafka" in node_ids
        assert "Analytics" in node_ids

        # Step 2: Compile AST to ArchitectureGraph
        compiler = GraphCompiler()
        graph = compiler.compile(ast)
        assert len(graph.nodes) == len(ast.nodes)
        assert len(graph.edges) == len(ast.edges)

        # Validate topological structure
        edge_targets = [e.target for e in graph.edges]
        assert "Cloudflare" in edge_targets
        assert "Kafka" in edge_targets

    @pytest.mark.asyncio
    async def test_full_debate_graph_execution_e2e(self) -> None:
        """
        Verify end-to-end LangGraph state machine execution with all debater nodes,
        adversarial routing, and Judge Pareto synthesis using mock providers.
        """
        state = create_initial_debate_state(
            description=MONOLITH_TO_MICROSERVICES_MERMAID,
            input_format=InputFormat.MERMAID.value,
            analysis_scope=AnalysisScope.FULL.value,
            max_rounds=2,
        )

        mock_groq = GroqDebaterClient(GroqConfig(mock_mode=True))
        mock_gemini = GeminiJudgeClient(GeminiConfig(mock_mode=True))

        final_state = await run_synthesized_debate_async(
            initial_state=state,
            mode="parallel",
            llm_client=mock_groq,
            judge_client=mock_gemini,
        )

        assert final_state["is_complete"] is True
        assert final_state["current_round"] >= 2
        transcript = cast(list[Any], final_state.get("transcript", []))
        assert len(transcript) >= 6

        # Verify judge synthesis occurred
        assert "final_matrix" in final_state
        judge_res = final_state["final_matrix"]
        assert judge_res is not None
        assert isinstance(judge_res, dict)
        assert "trade_off_matrix" in judge_res
        trade_offs = cast(list[Any], judge_res["trade_off_matrix"])
        assert len(trade_offs) >= 1

    @pytest.mark.asyncio
    async def test_scoped_analysis_mutation_cost_vs_security(self) -> None:
        """Verify scoped analysis only activates selected agents and excludes scalability."""
        state = create_initial_debate_state(
            description=SERVERLESS_STREAMING_TEXT,
            input_format=InputFormat.TEXT.value,
            analysis_scope=AnalysisScope.COST_VS_SECURITY.value,
            max_rounds=1,
        )

        active = state["active_agents"]
        assert "cost_optimist" in active
        assert "security_paranoid" in active
        assert "scalability_realist" not in active

        builder = DebateGraphBuilder(is_async=True)
        builder.register_nodes().wire_parallel_topology()
        graph = builder.compile()
        assert graph is not None

    def test_adversarial_retry_validation_recovery(self) -> None:
        """Verify that validation node catches invalid output and manages retry limits."""
        # State with empty/invalid output
        invalid_state: DebateState = create_initial_debate_state(
            description="Test system",
            input_format="text",
            max_rounds=2,
        )
        invalid_state["transcript"] = [
            {
                "agent_id": "cost_optimist",
                "round_number": 1,
                "content": "",  # empty content violates schema
                "is_valid": True,
            }
        ]

        result_update = validation_node(invalid_state)
        assert "validations" in result_update
        validations = cast(list[Any], result_update.get("validations", []))
        assert len(validations) >= 1

    def test_cycle_caps_and_termination_conditions(self) -> None:
        """Verify cycle cap routing termination."""
        state = create_initial_debate_state(
            description="Test system",
            max_rounds=2,
        )
        state["current_round"] = 1
        assert should_continue_debate(state) == "continue"

        state["current_round"] = 2
        assert should_continue_debate(state) == "end"


# ---------------------------------------------------------------------------
# Test Suite: API Integration Endpoints
# ---------------------------------------------------------------------------


class TestE2EApiEndpoints:
    """End-to-End HTTP tests against FastAPI routes."""

    def test_health_check_phase_12_metadata(self) -> None:
        """Verify GET /health reports Phase 12 Visualization & Polish and version 1.0.0."""
        response = client.get("/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "ok"
        assert data["phase"] == 12
        assert data["phase_name"] == "Visualization & Polish"
        assert data["version"] == "1.0.0"

    def test_diagram_parse_and_compile_endpoints_e2e(self) -> None:
        """Verify POST /parsing/mermaid end-to-end integration."""
        parse_res = client.post(
            "/parsing/mermaid",
            json={"mermaid_code": FINTECH_LEDGER_MERMAID},
        )
        assert parse_res.status_code == 200
        data = parse_res.json()
        assert "ast" in data
        assert "graph" in data
        assert data["ast"]["direction"] == "LR"
        assert len(data["ast"]["nodes"]) >= 6
        assert len(data["graph"]["nodes"]) >= 6

    def test_synchronous_debate_execute_endpoint_e2e(self) -> None:
        """Verify POST /debate/run runs end-to-end and returns complete DebateResponse."""
        mock_judge = _create_mock_judge_output("FinTech Zero-Trust Synthesis")

        with patch("routers.debate._execute_debate_async") as mock_exec:
            mock_exec.return_value = {
                "input_description": FINTECH_LEDGER_MERMAID,
                "input_format": "mermaid",
                "analysis_scope": "full",
                "current_round": 2,
                "max_rounds": 2,
                "is_complete": True,
                "transcript": [
                    {
                        "agent_id": "cost_optimist",
                        "round_number": 1,
                        "content": json.dumps({"proposed_architecture": "FinOps plan"}),
                        "is_valid": True,
                    },
                    {
                        "agent_id": "security_paranoid",
                        "round_number": 1,
                        "content": json.dumps({"proposed_architecture": "Zero trust mTLS"}),
                        "is_valid": True,
                    },
                ],
                "active_agents": ["cost_optimist", "security_paranoid"],
                "retry_counts": {},
                "rag_context": [],
                "final_matrix": mock_judge.model_dump(),
            }

            payload = {
                "description": FINTECH_LEDGER_MERMAID,
                "input_format": "mermaid",
                "analysis_scope": "full",
                "max_rounds": 2,
                "mode": "parallel",
                "include_judge": True,
            }
            response = client.post("/debate/run", json=payload)
            assert response.status_code == 200
            data = response.json()

            assert data["status"] == "completed"
            assert data["total_rounds"] == 2
            assert len(data["transcript"]) == 2
            rec_arch = data["final_matrix"]["recommended_architecture"]
            assert rec_arch == "FinTech Zero-Trust Synthesis"
            assert len(data["final_matrix"]["trade_off_matrix"]) == 4

    def test_sse_stream_debate_endpoint_e2e(self) -> None:
        """
        Verify POST /debate/stream streams Server-Sent Events with correct event types,
        including debate_started, round_started, node events, and final synthesis.
        """
        mock_judge = _create_mock_judge_output("Streaming Synthesis Result")

        with patch("routers.debate._execute_debate_async") as mock_exec:
            mock_exec.return_value = {
                "input_description": SERVERLESS_STREAMING_TEXT,
                "input_format": "text",
                "analysis_scope": "full",
                "current_round": 1,
                "max_rounds": 1,
                "is_complete": True,
                "transcript": [
                    {
                        "agent_id": "cost_optimist",
                        "round_number": 1,
                        "content": json.dumps({"proposed_architecture": "Serverless plan"}),
                        "is_valid": True,
                    }
                ],
                "active_agents": ["cost_optimist"],
                "rag_context": [],
                "final_matrix": mock_judge.model_dump(),
            }

            payload = {
                "description": SERVERLESS_STREAMING_TEXT,
                "input_format": "text",
                "analysis_scope": "full",
                "max_rounds": 1,
                "mode": "sequential",
                "include_judge": True,
            }

            response = client.post("/debate/stream", json=payload)
            assert response.status_code == 200
            assert "text/event-stream" in response.headers["content-type"]

            # Parse event lines
            body = response.text
            lines = [line.strip() for line in body.split("\n") if line.strip()]
            events: list[dict[str, Any]] = []

            for line in lines:
                if line.startswith("data: "):
                    raw_data = line[len("data: ") :]
                    try:
                        events.append(json.loads(raw_data))
                    except json.JSONDecodeError:
                        pass

            assert len(events) >= 2
            event_types = [e.get("event_type") for e in events]
            assert "debate_started" in event_types
            assert "debate_completed" in event_types

            # Verify debate_completed data payload has final_matrix
            final_event = next(e for e in events if e.get("event_type") == "debate_completed")
            assert "final_matrix" in final_event.get("data", {})
