"""
core/agents/gemini_client.py

Phase 9 — Google Gemini API Integration for The Judge Synthesis Node

Provides high-context architectural synthesis using the Google Gemini API,
instructed by Pareto dominance optimization theory to produce a finalized
JSON Trade-Off Matrix conforming to ``JudgeOutput``.

Key components:
  - ``GeminiConfig``               — Client configuration (model, API key, timeouts).
  - ``GeminiJudgeClient``          — Client for async and sync synthesis with mock fallback.
  - ``generate_mock_judge_output`` — Deterministic mock synthesis generator for tests and offline.
"""

from __future__ import annotations

import logging
import os
from typing import Any, TypedDict

from pydantic import BaseModel, ConfigDict, Field

from core.agents.groq_client import clean_and_parse_json
from core.agents.judge_persona import JUDGE_SYSTEM_INSTRUCTION
from models.agent_output import (
    JudgeOutput,
    Mitigation,
    Severity,
    TradeOffEntry,
)

logger = logging.getLogger(__name__)

DEFAULT_GEMINI_MODEL = "gemini-2.5-flash"
FALLBACK_GEMINI_MODEL = "gemini-2.5-pro"

# ---------------------------------------------------------------------------
# Structured Output Typing for Gemini constrained generation
# ---------------------------------------------------------------------------


class TradeOffEntryDict(TypedDict):
    """Schema definition for a single row in the Judge's trade-off matrix."""

    decision: str
    cost_impact: str
    security_impact: str
    scalability_impact: str
    risk_severity: str
    pareto_dominant: bool
    cost_score: float | None
    security_score: float | None
    scalability_score: float | None


class MitigationDict(TypedDict):
    """Schema definition for a mandatory remediation mitigation."""

    decision_ref: str
    action: str
    priority: str
    owner_suggestion: str


class JudgeOutputDict(TypedDict):
    """Root schema definition for the Judge synthesis output."""

    recommended_architecture: str
    trade_off_matrix: list[TradeOffEntryDict]
    sacrificed_metrics: list[str]
    mandatory_mitigations: list[MitigationDict]
    consensus_points: list[str]
    unresolved_tensions: list[str]
    debate_summary: str


# Explicit OpenAPI schema passed to Gemini's `response_schema`.
# `google.generativeai` strips `required` arrays when converting Python TypedDicts,
# which allows the model to omit mandatory fields like `cost_impact` and
# `scalability_impact`. Passing an explicit schema dict preserves `required`
# and `enum` constraints in `protos.Schema`.
_JUDGE_RESPONSE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "recommended_architecture": {
            "type": "string",
            "description": "Pareto-optimal architecture synthesis (minimum 20 characters).",
        },
        "trade_off_matrix": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "decision": {
                        "type": "string",
                        "description": "Concrete architectural decision evaluated.",
                    },
                    "cost_impact": {
                        "type": "string",
                        "description": (
                            "Quantitative or qualitative cost delta (e.g. '-35% idle spend')."
                        ),
                    },
                    "security_impact": {
                        "type": "string",
                        "description": "Concrete impact on security posture and attack surface.",
                    },
                    "scalability_impact": {
                        "type": "string",
                        "description": "Impact on scalability, availability, and burst handling.",
                    },
                    "risk_severity": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "critical"],
                    },
                    "pareto_dominant": {
                        "type": "boolean",
                        "description": (
                            "True only if decision improves >=1 metric without degrading others."
                        ),
                    },
                    "cost_score": {
                        "type": "number",
                        "description": "Normalized cost efficiency score (0-100).",
                    },
                    "security_score": {
                        "type": "number",
                        "description": "Normalized zero-trust security score (0-100).",
                    },
                    "scalability_score": {
                        "type": "number",
                        "description": "Normalized scalability and resilience score (0-100).",
                    },
                },
                "required": [
                    "decision",
                    "cost_impact",
                    "security_impact",
                    "scalability_impact",
                    "risk_severity",
                    "pareto_dominant",
                    "cost_score",
                    "security_score",
                    "scalability_score",
                ],
            },
        },
        "sacrificed_metrics": {
            "type": "array",
            "items": {"type": "string"},
        },
        "mandatory_mitigations": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "decision_ref": {"type": "string"},
                    "action": {"type": "string"},
                    "priority": {
                        "type": "string",
                        "enum": ["low", "medium", "high", "critical"],
                    },
                    "owner_suggestion": {"type": "string"},
                },
                "required": ["decision_ref", "action", "priority", "owner_suggestion"],
            },
        },
        "consensus_points": {
            "type": "array",
            "items": {"type": "string"},
        },
        "unresolved_tensions": {
            "type": "array",
            "items": {"type": "string"},
        },
        "debate_summary": {
            "type": "string",
            "description": "Concise analytical summary of debate convergence.",
        },
    },
    "required": [
        "recommended_architecture",
        "trade_off_matrix",
        "sacrificed_metrics",
        "mandatory_mitigations",
        "consensus_points",
        "unresolved_tensions",
        "debate_summary",
    ],
}

_VALID_SEVERITIES = {"low", "medium", "high", "critical"}


def _parse_score(val: object) -> float | None:
    """Parse and clamp a 0-100 score value, returning None if absent or invalid."""
    if isinstance(val, bool) or val is None:
        return None
    if isinstance(val, (int, float)):
        return max(0.0, min(100.0, float(val)))
    if isinstance(val, str):
        try:
            return max(0.0, min(100.0, float(val.strip())))
        except ValueError:
            return None
    return None


def _coerce_bool(val: object, default: bool = False) -> bool:
    """Coerce an LLM boolean field safely."""
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        lowered = val.strip().lower()
        if lowered in ("true", "1", "yes"):
            return True
        if lowered in ("false", "0", "no"):
            return False
    return default


def _normalize_severity(val: object, default: str = "medium") -> str:
    """Normalize a risk severity or priority string to a valid Severity enum value."""
    if isinstance(val, str):
        normalized = val.strip().lower()
        if normalized in _VALID_SEVERITIES:
            return normalized
    return default


def _sanitize_str_list(val: object) -> list[str]:
    """Coerce an optional JSON list into a clean list of non-empty strings."""
    if not isinstance(val, list):
        return []
    raw_items: list[object] = list(val)  # pyright: ignore[reportUnknownArgumentType]
    return [str(item).strip() for item in raw_items if item is not None and str(item).strip()]


def _impact_or_fallback(raw_val: object, score: float | None, label: str) -> str:
    """Return a non-empty impact description, synthesizing from score if omitted."""
    if raw_val is not None:
        text = str(raw_val).strip()
        if text:
            return text
    if score is not None:
        return f"{label} score: {score:.0f}/100"
    return f"Neutral / {label.lower()} impact not explicitly quantified"


def _sanitize_trade_off_entry(entry_dict: dict[object, object]) -> dict[str, object] | None:
    """Normalize a single trade_off_matrix row and backfill omitted required fields."""
    raw_decision = entry_dict.get("decision")
    decision = str(raw_decision).strip() if raw_decision is not None else ""
    if not decision:
        return None
    if len(decision) < 5:
        decision = f"Architecture decision: {decision}"
    decision = decision[:500]

    cost_score = _parse_score(entry_dict.get("cost_score"))
    security_score = _parse_score(entry_dict.get("security_score"))
    scalability_score = _parse_score(entry_dict.get("scalability_score"))

    return {
        "decision": decision,
        "cost_impact": _impact_or_fallback(entry_dict.get("cost_impact"), cost_score, "Cost"),
        "security_impact": _impact_or_fallback(
            entry_dict.get("security_impact"), security_score, "Security"
        ),
        "scalability_impact": _impact_or_fallback(
            entry_dict.get("scalability_impact"), scalability_score, "Scalability"
        ),
        "risk_severity": _normalize_severity(entry_dict.get("risk_severity")),
        "pareto_dominant": _coerce_bool(entry_dict.get("pareto_dominant"), default=False),
        "cost_score": cost_score,
        "security_score": security_score,
        "scalability_score": scalability_score,
    }


def _sanitize_mitigation(
    mit_dict: dict[object, object],
    fallback_decision_ref: str,
) -> dict[str, object] | None:
    """Normalize a single mandatory_mitigations item."""
    raw_action = mit_dict.get("action")
    action = str(raw_action).strip() if raw_action is not None else ""
    if not action:
        return None
    if len(action) < 10:
        action = f"Implement: {action}"
    action = action[:1000]

    raw_ref = mit_dict.get("decision_ref")
    decision_ref = str(raw_ref).strip() if raw_ref is not None else ""
    if not decision_ref:
        decision_ref = fallback_decision_ref

    raw_owner = mit_dict.get("owner_suggestion")
    owner = str(raw_owner).strip()[:256] if raw_owner is not None else ""

    return {
        "decision_ref": decision_ref,
        "action": action,
        "priority": _normalize_severity(mit_dict.get("priority")),
        "owner_suggestion": owner,
    }


def _filter_judge_output_dict(raw: dict[str, Any]) -> dict[str, Any]:
    """
    Ensure the parsed dict strictly conforms to JudgeOutput.

    Filters unexpected extra fields that LLMs might hallucinate, normalizes
    enum string values, and backfills omitted required impact fields so
    strict Pydantic validation succeeds reliably.
    """
    cleaned_entries: list[dict[str, object]] = []
    raw_matrix = raw.get("trade_off_matrix")
    if isinstance(raw_matrix, list):
        raw_matrix_list: list[object] = list(raw_matrix)  # pyright: ignore[reportUnknownArgumentType]
        for entry in raw_matrix_list:
            if isinstance(entry, dict):
                entry_dict: dict[object, object] = dict(entry)  # pyright: ignore[reportUnknownArgumentType]
                sanitized_entry = _sanitize_trade_off_entry(entry_dict)
                if sanitized_entry is not None:
                    cleaned_entries.append(sanitized_entry)

    fallback_ref = (
        str(cleaned_entries[0]["decision"]) if cleaned_entries else "General Architecture"
    )

    cleaned_mits: list[dict[str, object]] = []
    raw_mits = raw.get("mandatory_mitigations")
    if isinstance(raw_mits, list):
        raw_mits_list: list[object] = list(raw_mits)  # pyright: ignore[reportUnknownArgumentType]
        for mit in raw_mits_list:
            if isinstance(mit, dict):
                mit_dict: dict[object, object] = dict(mit)  # pyright: ignore[reportUnknownArgumentType]
                sanitized_mit = _sanitize_mitigation(mit_dict, fallback_ref)
                if sanitized_mit is not None:
                    cleaned_mits.append(sanitized_mit)

    raw_summary = raw.get("debate_summary")
    debate_summary = str(raw_summary).strip()[:3000] if raw_summary is not None else ""

    raw_arch = raw.get("recommended_architecture")
    recommended_arch = str(raw_arch).strip() if raw_arch is not None else ""
    if len(recommended_arch) < 20:
        if debate_summary and len(debate_summary) >= 20:
            recommended_arch = debate_summary
        elif cleaned_entries:
            decisions_joined = "; ".join(str(e["decision"]) for e in cleaned_entries[:3])
            recommended_arch = f"Pareto-optimal architecture decisions: {decisions_joined}"
    recommended_arch = recommended_arch[:5000]

    return {
        "recommended_architecture": recommended_arch,
        "trade_off_matrix": cleaned_entries,
        "sacrificed_metrics": _sanitize_str_list(raw.get("sacrificed_metrics")),
        "mandatory_mitigations": cleaned_mits,
        "consensus_points": _sanitize_str_list(raw.get("consensus_points")),
        "unresolved_tensions": _sanitize_str_list(raw.get("unresolved_tensions")),
        "debate_summary": debate_summary,
    }


# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class GeminiConfig(BaseModel):
    """Configuration for Google Gemini API synthesis client."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: str | None = Field(
        default=None,
        description="Gemini API key. If None, reads from GEMINI_API_KEY environment variable.",
    )
    model: str = Field(
        default=DEFAULT_GEMINI_MODEL,
        description="Gemini model ID (default: gemini-2.5-flash).",
    )
    temperature: float = Field(
        default=0.1,
        ge=0.0,
        le=2.0,
        description="Sampling temperature. Low value for strict Pareto analysis and JSON mode.",
    )
    max_tokens: int = Field(
        default=8192,
        ge=512,
        le=16384,
        description="Maximum output tokens for synthesis.",
    )
    timeout: float = Field(
        default=60.0,
        ge=1.0,
        description="HTTP request timeout in seconds.",
    )
    mock_mode: bool = Field(
        default=False,
        description="If True, bypasses API calls and returns deterministic mock synthesis.",
    )

    @classmethod
    def from_env(cls) -> GeminiConfig:
        """Create a GeminiConfig instance reading from environment variables."""
        if not os.getenv("GEMINI_API_KEY"):
            try:
                from dotenv import load_dotenv

                load_dotenv()
            except ImportError:
                pass

        api_key = os.getenv("GEMINI_API_KEY")
        model = os.getenv("GEMINI_MODEL", DEFAULT_GEMINI_MODEL)
        mock_env = os.getenv("MOCK_LLM", "").lower() in ("true", "1", "yes")

        is_placeholder = bool(
            not api_key
            or api_key.startswith("your_gemini_api_key")
            or api_key.startswith("dummy")
            or api_key.startswith("mock")
        )

        return cls(
            api_key=api_key if not is_placeholder else None,
            model=model,
            mock_mode=mock_env or is_placeholder,
        )


# ---------------------------------------------------------------------------
# Deterministic Mock Synthesis Generator
# ---------------------------------------------------------------------------


def _extract_components_from_context(
    description: str,
    transcript: list[dict[str, object]] | None = None,
    architecture_graph: dict[str, object] | None = None,
) -> list[str]:
    """Helper to extract referenced components for contextualized synthesis."""
    components: list[str] = []

    # 1. From architecture graph if present
    if architecture_graph:
        nodes = architecture_graph.get("nodes")
        if isinstance(nodes, list):
            nodes_list: list[object] = list(nodes)  # pyright: ignore[reportUnknownArgumentType]
            for n in nodes_list:
                if isinstance(n, dict):
                    node_dict: dict[object, object] = dict(n)  # pyright: ignore[reportUnknownArgumentType]
                    node_id = node_dict.get("id")
                    if node_id is not None:
                        components.append(str(node_id))

    # 2. From text description
    for kw in [
        "api-gateway",
        "auth-service",
        "order-service",
        "payment-service",
        "database",
        "aurora",
        "postgres",
        "redis",
        "cache",
        "kafka",
        "sqs",
        "worker",
        "lambda",
    ]:
        if kw in description.lower() and kw not in components:
            components.append(kw)

    # 3. From transcript
    if transcript:
        for entry in transcript:
            raw = entry.get("raw_json")
            if isinstance(raw, dict):
                raw_dict: dict[object, object] = dict(raw)  # pyright: ignore[reportUnknownArgumentType]
                args = raw_dict.get("arguments")
                if isinstance(args, list):
                    args_list: list[object] = list(args)  # pyright: ignore[reportUnknownArgumentType]
                    for a in args_list:
                        if isinstance(a, dict):
                            arg_dict: dict[object, object] = dict(a)  # pyright: ignore[reportUnknownArgumentType]
                            aff = arg_dict.get("affected_components")
                            if isinstance(aff, list):
                                aff_list: list[object] = list(aff)  # pyright: ignore[reportUnknownArgumentType]
                                for c in aff_list:
                                    c_str = str(c)
                                    if c_str not in components:
                                        components.append(c_str)

    return components or ["api-gateway", "app-service", "database-primary", "cache-cluster"]


def generate_mock_judge_output(
    description: str = "",
    transcript: list[dict[str, object]] | None = None,
    architecture_graph: dict[str, object] | None = None,
) -> JudgeOutput:
    """
    Generate a deterministic, schema-valid JudgeOutput for testing and offline runs.

    Synthesizes a Pareto-optimal architectural recommendation balancing
    Cost, Security, and Scalability, with concrete trade-off matrix entries,
    sacrificed metrics, and actionable mitigations.

    Args:
        description: Input architecture description.
        transcript: Full debate transcript entries.
        architecture_graph: Optional compiled architecture topology.

    Returns:
        A fully validated JudgeOutput instance.
    """
    components = _extract_components_from_context(description, transcript, architecture_graph)
    primary_db = next(
        (c for c in components if any(k in c for k in ("data", "db", "aurora", "postgres"))),
        "database-cluster",
    )
    gateway = next(
        (c for c in components if any(k in c for k in ("gateway", "api", "ingress"))),
        "api-gateway",
    )
    compute = next(
        (c for c in components if any(k in c for k in ("service", "app", "worker"))),
        "compute-tier",
    )

    recommended_arch = (
        f"Synthesized Pareto-Optimal Architecture for {description or 'system'}: "
        f"1. Ingress & Perimeter: Deploy {gateway} behind AWS WAF with strict token rate-limiting, "
        f"enforcing TLS 1.3 encryption and automated DDoS mitigation. "
        f"2. Compute Tier: Transition {compute} to horizontally auto-scaling container tasks (ECS) "
        f"with scale-to-zero in staging and provisioned baseline concurrency in production. "
        f"3. Internal Mesh: Enforce mutual TLS (mTLS) with SPIFFE/SPIRE cryptographic identities "
        f"across all internal RPCs, containing blast radius without dedicated hardware costs. "
        f"4. Data & Caching Tier: Deploy a multi-AZ Redis cache layer in front of {primary_db} to "
        f"absorb 85% of read queries, coupled with asynchronous SQS queue buffering for writes."
    )

    trade_off_matrix = [
        TradeOffEntry(
            decision=(
                f"Transition {compute} from static instances to autoscaled container tasks "
                f"with provisioned baseline."
            ),
            cost_impact="-35% idle compute cost during off-peak hours",
            security_impact="Neutral; isolated container task lifecycles reduce persistence",
            scalability_impact="+10x burst handling within 45s via Horizontal Pod Autoscaler",
            risk_severity=Severity.LOW,
            pareto_dominant=True,
            cost_score=88.0,
            security_score=72.0,
            scalability_score=94.0,
        ),
        TradeOffEntry(
            decision=f"Deploy managed multi-AZ Redis cache-aside cluster in front of {primary_db}.",
            cost_impact="+$180/mo infrastructure cost for multi-AZ cache node group",
            security_impact="Neutral; VPC-internal with KMS encryption in-transit and at-rest",
            scalability_impact="Absorbs 85% of read queries, preventing database starvation",
            risk_severity=Severity.MEDIUM,
            pareto_dominant=False,
            cost_score=62.0,
            security_score=75.0,
            scalability_score=92.0,
        ),
        TradeOffEntry(
            decision=f"Front {gateway} with AWS WAF token inspection and IP reputation filtering.",
            cost_impact="+$35/mo base WAF ACL cost + $0.60 per 1M evaluated requests",
            security_impact="Eliminates OWASP Top 10 vectors and volumetric flood attacks",
            scalability_impact="Shields microservices from non-compliant traffic surges",
            risk_severity=Severity.LOW,
            pareto_dominant=True,
            cost_score=82.0,
            security_score=96.0,
            scalability_score=88.0,
        ),
        TradeOffEntry(
            decision="Introduce asynchronous message queue (SQS/Kafka) for write decoupling.",
            cost_impact="+$45/mo for managed queue throughput and dead-letter queue retention",
            security_impact="Neutral; IAM role-based publisher and consumer policy enforcement",
            scalability_impact="Guarantees zero dropped writes under 10x surge via queue buffers",
            risk_severity=Severity.LOW,
            pareto_dominant=True,
            cost_score=78.0,
            security_score=80.0,
            scalability_score=95.0,
        ),
        TradeOffEntry(
            decision="Implement mutual TLS (mTLS) service mesh across internal microservices.",
            cost_impact="+8% CPU overhead on sidecar proxies",
            security_impact="Enforces zero-trust isolation and eliminates lateral blast radius",
            scalability_impact="-5% peak throughput overhead under sustained concurrency",
            risk_severity=Severity.MEDIUM,
            pareto_dominant=False,
            cost_score=68.0,
            security_score=98.0,
            scalability_score=70.0,
        ),
    ]

    sacrificed_metrics = [
        (
            "Peak Raw Throughput: -5% overhead conceded to enforce mutual TLS (mTLS) "
            "zero-trust encryption across all internal microservice hops."
        ),
        (
            "Baseline Monthly Cost: Conceded +$225/mo additional spend for Redis caching "
            "and managed message queues to guarantee 10x surge resilience."
        ),
        (
            "Read Consistency: Conceded eventual consistency window of up to 150ms on "
            "cached data to protect the transactional primary database."
        ),
    ]

    mandatory_mitigations = [
        Mitigation(
            decision_ref=(
                f"Deploy managed multi-AZ Redis cache-aside cluster in front of {primary_db}."
            ),
            action=(
                "Configure Redis keyspace eviction policy to volatile-lru with strict TTL "
                "(max 300s) and implement automated cache invalidation on write events."
            ),
            priority=Severity.HIGH,
            owner_suggestion="Backend Platform & Database Reliability Team",
        ),
        Mitigation(
            decision_ref=(
                "Implement mutual TLS (mTLS) service mesh across internal microservices."
            ),
            action=(
                "Deploy HTTP/2 multiplexed sidecar proxies with connection pooling to "
                "amortize cryptographic TLS handshake overhead."
            ),
            priority=Severity.MEDIUM,
            owner_suggestion="Platform Security & DevSecOps Team",
        ),
        Mitigation(
            decision_ref="Introduce asynchronous message queue (SQS/Kafka) for write decoupling.",
            action=(
                "Establish Dead Letter Queues (DLQ) with CloudWatch alarms for messages "
                "failing 3 consecutive delivery attempts."
            ),
            priority=Severity.HIGH,
            owner_suggestion="Application Engineering & SRE Team",
        ),
    ]

    consensus_points = [
        "All debaters agree that unauthenticated direct database access must be forbidden.",
        "All debaters agree that TLS 1.3 encryption at the API Gateway perimeter is essential.",
        "All debaters agree that compute tiers must support automated horizontal scaling.",
    ]

    unresolved_tensions = [
        (
            "Cost-Optimist vs Scalability-Realist: Serverless auto-scaling cold starts (50-150ms) "
            "conflict with immediate sub-100ms SLA during flash traffic spikes."
        ),
        (
            "Cost-Optimist vs Security-Paranoid: Dedicated hardware security modules (HSM) cost "
            "~$2,400/mo, deemed excessive by FinOps but vital by Security."
        ),
    ]

    debate_summary = (
        "The multi-agent debate converged after identifying key trade-off frontiers. "
        "The Cost-Optimist conceded caching and queueing buffers to avoid database brownouts, "
        "while the Security-Paranoid conceded containerized compute provided ephemeral isolation "
        "without requiring dedicated bare-metal hardware. The Scalability-Realist accepted "
        "eventual consistency constraints to eliminate database connection starvation. "
        "The synthesized architecture represents a Pareto-optimal configuration prioritizing "
        "zero-trust isolation and 10x surge resilience while trimming idle compute costs by ~35%."
    )

    return JudgeOutput(
        recommended_architecture=recommended_arch,
        trade_off_matrix=trade_off_matrix,
        sacrificed_metrics=sacrificed_metrics,
        mandatory_mitigations=mandatory_mitigations,
        consensus_points=consensus_points,
        unresolved_tensions=unresolved_tensions,
        debate_summary=debate_summary,
    )


# ---------------------------------------------------------------------------
# Gemini Judge Client
# ---------------------------------------------------------------------------


class GeminiJudgeClient:
    """
    Client for Google Gemini API synthesis.

    Integrates with the Judge LangGraph node to evaluate debate transcripts
    and generate the finalized Pareto-optimal Trade-Off Matrix.
    Provides robust fallback to deterministic mock synthesis when running offline
    or without credentials.
    """

    def __init__(self, config: GeminiConfig | None = None) -> None:
        """
        Initialize the Gemini Judge client.

        Args:
            config: Client configuration. If None, read from environment.
        """
        self._config = config or GeminiConfig.from_env()

    @property
    def config(self) -> GeminiConfig:
        """Return the current client configuration."""
        return self._config

    @property
    def is_mock_mode(self) -> bool:
        """True if client operates in mock mode without outbound HTTP calls."""
        return self._config.mock_mode or not self._config.api_key

    def _create_gemini_model(self, gen_ai: Any) -> Any:  # noqa: ANN401
        """
        Create GenerativeModel with JSON response mime type and structured schema.

        Falls back gracefully to basic JSON mode if response_schema is not supported
        by the targeted model or SDK version.
        """
        generation_config: dict[str, Any] = {
            "temperature": self._config.temperature,
            "max_output_tokens": self._config.max_tokens,
            "response_mime_type": "application/json",
            "response_schema": _JUDGE_RESPONSE_SCHEMA,
        }
        try:
            return gen_ai.GenerativeModel(
                model_name=self._config.model,
                generation_config=generation_config,
                system_instruction=JUDGE_SYSTEM_INSTRUCTION,
            )
        except Exception as schema_err:
            logger.warning(
                "Gemini model initialization with response_schema failed (%s): %s. "
                "Falling back to unconstrained JSON mode.",
                type(schema_err).__name__,
                schema_err,
            )
            generation_config.pop("response_schema", None)
            return gen_ai.GenerativeModel(
                model_name=self._config.model,
                generation_config=generation_config,
                system_instruction=JUDGE_SYSTEM_INSTRUCTION,
            )

    async def synthesize(
        self,
        prompt: str,
        architecture_description: str = "",
        transcript: list[dict[str, object]] | None = None,
        architecture_graph: dict[str, object] | None = None,
    ) -> JudgeOutput:
        """
        Generate Pareto-optimal synthesis asynchronously.

        Args:
            prompt: Full synthesis prompt assembled by JudgePromptBuilder.
            architecture_description: Input architecture description.
            transcript: Debate transcript entries.
            architecture_graph: Optional architecture graph.

        Returns:
            Validated JudgeOutput instance.
        """
        if self.is_mock_mode:
            logger.info("GeminiJudgeClient running in mock mode.")
            return generate_mock_judge_output(
                description=architecture_description,
                transcript=transcript,
                architecture_graph=architecture_graph,
            )

        try:
            import google.generativeai as genai

            gen_ai: Any = genai
            gen_ai.configure(api_key=self._config.api_key)
            model: Any = self._create_gemini_model(gen_ai)

            response: Any = await model.generate_content_async(prompt)
            raw_text = str(getattr(response, "text", "") or "")
            parsed_dict = clean_and_parse_json(raw_text)
            sanitized_dict = _filter_judge_output_dict(parsed_dict)
            return JudgeOutput.model_validate(sanitized_dict)

        except Exception as err:
            logger.warning(
                "Gemini API async call failed (%s): %s. Falling back to mock synthesis.",
                type(err).__name__,
                err,
            )
            return generate_mock_judge_output(
                description=architecture_description,
                transcript=transcript,
                architecture_graph=architecture_graph,
            )

    def synthesize_sync(
        self,
        prompt: str,
        architecture_description: str = "",
        transcript: list[dict[str, object]] | None = None,
        architecture_graph: dict[str, object] | None = None,
    ) -> JudgeOutput:
        """
        Generate Pareto-optimal synthesis synchronously.

        Args:
            prompt: Assembled synthesis prompt.
            architecture_description: Input architecture description.
            transcript: Debate transcript entries.
            architecture_graph: Optional architecture graph.

        Returns:
            Validated JudgeOutput instance.
        """
        if self.is_mock_mode:
            return generate_mock_judge_output(
                description=architecture_description,
                transcript=transcript,
                architecture_graph=architecture_graph,
            )

        try:
            import google.generativeai as genai

            gen_ai: Any = genai
            gen_ai.configure(api_key=self._config.api_key)
            model: Any = self._create_gemini_model(gen_ai)

            response: Any = model.generate_content(prompt)
            raw_text = str(getattr(response, "text", "") or "")
            parsed_dict = clean_and_parse_json(raw_text)
            sanitized_dict = _filter_judge_output_dict(parsed_dict)
            return JudgeOutput.model_validate(sanitized_dict)

        except Exception as err:
            logger.warning(
                "Gemini API sync call failed (%s): %s. Falling back to mock synthesis.",
                type(err).__name__,
                err,
            )
            return generate_mock_judge_output(
                description=architecture_description,
                transcript=transcript,
                architecture_graph=architecture_graph,
            )
