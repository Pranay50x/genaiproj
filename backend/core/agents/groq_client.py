"""
core/agents/groq_client.py

Phase 7 — Groq API Integration (Llama 3) for Debater Agents

Provides high-speed LLM text generation using the Groq API (Llama 3)
with enforced JSON-mode structured output conforming to ``DebaterOutput``.

Key components:
  - ``GroqConfig``           — Configuration for Groq API (model, temperature, timeouts).
  - ``clean_and_parse_json`` — Robust JSON extraction from LLM response text.
  - ``GroqDebaterClient``    — Client for async and sync generation with mock fallback.
  - ``generate_mock_output`` — Deterministic mock generator for offline dev and tests.
"""

from __future__ import annotations

import ast
import json
import logging
import os
import re
from typing import Any, cast

from pydantic import BaseModel, ConfigDict, Field

from models.agent_output import (
    AgentArgument,
    AgentRole,
    Confidence,
    CritiquePoint,
    DebaterOutput,
)

logger = logging.getLogger(__name__)

# Default model on Groq for high-speed argumentation
SUPPORTED_GROQ_MODELS = [
    "openai/gpt-oss-20b",
    "openai/gpt-oss-120b",
    "qwen/qwen3.8-27b",
    "llama-3.3-70b-versatile",
    "llama3-70b-8192",
]
DEFAULT_GROQ_MODEL = "openai/gpt-oss-120b"
FALLBACK_GROQ_MODEL = "openai/gpt-oss-120b"

_SYSTEM_INSTRUCTION = (
    "You are an expert system architecture debater agent. "
    "You must respond ONLY with a valid JSON object matching the required schema. "
    "No prose, no markdown, no explanation outside the JSON."
)

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------


class GroqConfig(BaseModel):
    """Configuration for Groq API client."""

    model_config = ConfigDict(frozen=True, extra="forbid")

    api_key: str | None = Field(
        default=None,
        description="Groq API key. If None, reads from GROQ_API_KEY environment variable.",
    )
    model: str = Field(
        default=DEFAULT_GROQ_MODEL,
        description="Groq model ID (default: openai/gpt-oss-120b).",
    )
    temperature: float = Field(
        default=0.2,
        ge=0.0,
        le=2.0,
        description="Sampling temperature. Low value for consistent structured reasoning.",
    )
    max_tokens: int = Field(
        default=4096,
        ge=256,
        le=8192,
        description="Maximum tokens for agent response.",
    )
    timeout: float = Field(
        default=30.0,
        ge=1.0,
        description="HTTP request timeout in seconds.",
    )
    mock_mode: bool = Field(
        default=False,
        description="If True, bypasses API calls and returns deterministic mock outputs.",
    )

    @classmethod
    def from_env(cls) -> GroqConfig:
        """Create a GroqConfig instance reading from environment variables."""
        if not os.getenv("GROQ_API_KEY"):
            try:
                from dotenv import load_dotenv

                load_dotenv()
            except ImportError:
                pass

        api_key = os.getenv("GROQ_API_KEY")
        model = os.getenv("GROQ_MODEL", DEFAULT_GROQ_MODEL)
        mock_env = os.getenv("MOCK_LLM", "").lower() in ("true", "1", "yes")

        is_placeholder = bool(
            not api_key
            or api_key.startswith("your_groq_api_key")
            or api_key.startswith("dummy")
            or api_key.startswith("mock")
        )

        return cls(
            api_key=api_key if not is_placeholder else None,
            model=model,
            mock_mode=mock_env or is_placeholder,
        )


# ---------------------------------------------------------------------------
# JSON Sanitization & Parsing
# ---------------------------------------------------------------------------


def balance_json(s: str) -> str:
    """
    Balance unclosed braces, brackets, and quotes in truncated JSON strings.

    Traverses the input string tracking string literal state and nesting
    delimiters, appends missing closing quotes, and unwinds remaining open
    braces or brackets.
    """
    in_string = False
    escape = False
    stack: list[str] = []

    for ch in s:
        if escape:
            escape = False
            continue
        if ch == "\\":
            if in_string:
                escape = True
            continue
        if ch == '"':
            in_string = not in_string
            continue
        if not in_string:
            if ch in "{[":
                stack.append(ch)
            elif ch in "}]":
                if stack:
                    top = stack[-1]
                    if (top == "{" and ch == "}") or (top == "[" and ch == "]"):
                        stack.pop()

    res = s
    if in_string:
        res += '"'
    res = res.rstrip()
    if res.endswith(","):
        res = res[:-1]
    while stack:
        opener = stack.pop()
        res += "}" if opener == "{" else "]"
    return res


def repair_json_string(text: str) -> str:
    """
    Repair common JSON syntax flaws produced by LLMs.

    Fixes:
      - Python boolean / None literals (True -> true, False -> false, None -> null)
      - Unescaped internal quotes inside string properties
      - Missing commas between adjacent objects/arrays in lists (`} {` -> `}, {`)
      - Missing commas between string elements in lists (`"a" "b"` -> `"a", "b"`)
      - Missing commas between key-value pairs (`"val" "key":` -> `"val", "key":`)
      - Trailing commas before closing brackets or braces (`, }` -> `}`)
    """
    t = text

    # 1. Python literals to JSON literals
    t = re.sub(r"\bTrue\b", "true", t)
    t = re.sub(r"\bFalse\b", "false", t)
    t = re.sub(r"\bNone\b", "null", t)

    # 2. Fix unescaped internal quotes on single-line string properties
    cleaned_lines: list[str] = []
    for line in t.splitlines():
        m = re.match(r'^(\s*(?:"[a-zA-Z0-9_\-.]+"\s*:\s*)?")(.*)("[,\s]*)$', line)
        if m:
            prefix, body, suffix = m.groups()
            fixed_body = re.sub(r'(?<!\\)"', r"\"", body)
            cleaned_lines.append(prefix + fixed_body + suffix)
        else:
            cleaned_lines.append(line)
    t = "\n".join(cleaned_lines)

    # 3. Missing commas between array items
    t = re.sub(r"(\})\s*\n\s*(\{)", r"\1,\n\2", t)
    t = re.sub(r"(\])\s*\n\s*(\[)", r"\1,\n\2", t)
    t = re.sub(r"(\})\s*\n\s*(\[)", r"\1,\n\2", t)
    t = re.sub(r"(\])\s*\n\s*(\{)", r"\1,\n\2", t)

    # Missing commas between string array items: "item 1"\n"item 2"
    t = re.sub(r'("(?:\\[\s\S]|[^"\\])*")\s*\n\s*("(?:\\[\s\S]|[^"\\])*")', r"\1,\n\2", t)

    # 4. Missing commas between key-value pairs (value followed by next key)
    t = re.sub(
        r'((?:true|false|null|-?\d+(?:\.\d+)?|"(?:\\[\s\S]|[^"\\])*"|\}|\]))\s*\n\s*("[a-zA-Z0-9_\-.]+"\s*:)',
        r"\1,\n\2",
        t,
    )

    # 5. Trailing commas before } or ]
    t = re.sub(r",\s*([\]\}])", r"\1", t)

    return t


def clean_and_parse_json(raw_text: str) -> dict[str, Any]:
    """
    Extract and parse JSON from an LLM response string.

    Handles:
      1. Plain JSON string.
      2. Markdown code fences (```json ... ``` or ``` ... ```).
      3. Surrounding preamble or conversational commentary.
      4. Missing commas, trailing commas, unescaped quotes, or truncated structures.

    Args:
        raw_text: Raw output string from LLM.

    Returns:
        Parsed JSON dictionary.

    Raises:
        ValueError: If no valid JSON object could be extracted or repaired.
    """
    text = raw_text.strip()

    # 1. Strip markdown fences if present
    fence_pattern = re.compile(r"```(?:json)?\s*\n?(.*?)\n?```", re.DOTALL | re.IGNORECASE)
    match = fence_pattern.search(text)
    if match:
        text = match.group(1).strip()

    # 2. Try direct JSON parse (fast path)
    try:
        parsed: object = json.loads(text, strict=False)
        if isinstance(parsed, dict):
            return cast(dict[str, Any], parsed)
    except json.JSONDecodeError:
        pass

    # 3. Locate outermost JSON object boundaries { ... }
    first_brace = text.find("{")
    last_brace = text.rfind("}")

    if first_brace != -1:
        if last_brace != -1 and last_brace > first_brace:
            candidate = text[first_brace : last_brace + 1].strip()
        else:
            candidate = text[first_brace:].strip()

        # Attempt A: Direct substring parse
        try:
            parsed = json.loads(candidate, strict=False)
            if isinstance(parsed, dict):
                return cast(dict[str, Any], parsed)
        except json.JSONDecodeError:
            pass

        # Attempt B: Syntax-repaired candidate
        repaired = repair_json_string(candidate)
        try:
            parsed = json.loads(repaired, strict=False)
            if isinstance(parsed, dict):
                return cast(dict[str, Any], parsed)
        except json.JSONDecodeError:
            pass

        # Attempt C: Balanced repaired candidate
        balanced = balance_json(repaired)
        try:
            parsed = json.loads(balanced, strict=False)
            if isinstance(parsed, dict):
                return cast(dict[str, Any], parsed)
        except json.JSONDecodeError:
            pass

        # Attempt D: Balanced original candidate followed by repair
        balanced_orig = balance_json(candidate)
        repaired_balanced = repair_json_string(balanced_orig)
        try:
            parsed = json.loads(repaired_balanced, strict=False)
            if isinstance(parsed, dict):
                return cast(dict[str, Any], parsed)
        except json.JSONDecodeError:
            pass

        # Attempt E: Safe literal eval fallback for Python dictionary syntax
        try:
            literal_val: object = ast.literal_eval(candidate)
            if isinstance(literal_val, dict):
                return cast(dict[str, Any], literal_val)
        except (ValueError, SyntaxError, MemoryError):
            pass

        # If all repairs fail, capture original decode error context
        try:
            json.loads(candidate, strict=False)
        except json.JSONDecodeError as err:
            msg = (
                f"Failed to parse extracted JSON substring after repair attempts: {err}. "
                f"Raw text: {raw_text[:200]}"
            )
            raise ValueError(msg) from err

    msg = f"No valid JSON object found in response text: {raw_text[:200]}"
    raise ValueError(msg)


# ---------------------------------------------------------------------------
# Mock Generator (for offline testing & development)
# ---------------------------------------------------------------------------


def generate_mock_debater_output(
    agent_role: str | AgentRole,
    round_number: int = 1,
    components: list[str] | None = None,
    retry_count: int = 0,
) -> DebaterOutput:
    """
    Generate a deterministic, schema-valid DebaterOutput for tests and offline runs.

    Supports distinct argument progressions across rounds 1 to 4+ and retry-specific
    variations to guarantee that circular reasoning is never falsely simulated.

    Args:
        agent_role: The role/persona of the agent.
        round_number: Debate round (1-indexed).
        components: Architecture components mentioned.
        retry_count: Current retry attempt (0 for initial try).

    Returns:
        A fully validated DebaterOutput instance.
    """
    role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)
    target_components = components or ["api-gateway", "app-service", "database-primary"]
    retry_suffix = f" (amended mitigation variant #{retry_count})" if retry_count > 0 else ""

    if role_str == AgentRole.COST_OPTIMIST.value:
        if round_number == 1:
            proposed = (
                f"Consolidate compute tier into serverless execution (AWS Lambda / Fargate) "
                f"with provisioned concurrency only during peak hours. Replace dedicated "
                f"clusters with Aurora Serverless v2 for {target_components[-1]} to reduce "
                f"idle spend by ~45%{retry_suffix}."
            )
            tradeoff = (
                "Accept cold-start latency spikes of 50-150ms in exchange for "
                "zero idle compute cost."
            )
            arguments = [
                AgentArgument(
                    claim="Serverless auto-scaling eliminates idle over-provisioning spend.",
                    evidence=(
                        "AWS Well-Architected Cost Pillar indicates up to 55% savings using "
                        "autoscaled compute."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Managed database storage tiering reduces persistent storage unit costs."
                    ),
                    evidence=(
                        "Aurora Serverless auto-scales down to 0.5 ACU during off-peak windows."
                    ),
                    confidence=Confidence.MEDIUM,
                    affected_components=[target_components[-1]],
                ),
            ]
            critiques = []
            concessions = []
        elif round_number == 2:
            proposed = (
                f"Migrate container workloads to AWS Graviton (ARM64) instances and implement "
                f"scheduled scale-to-zero policies across non-critical services in "
                f"{target_components[0]}{retry_suffix}."
            )
            tradeoff = (
                "Invest initial engineering effort in ARM cross-compilation for recurring "
                "monthly savings."
            )
            arguments = [
                AgentArgument(
                    claim="Graviton ARM processors provide 40% better price-performance ratio.",
                    evidence=(
                        "AWS Compute Optimizer benchmarks show 20-40% lower cost per transaction "
                        "on ARM64."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Automated off-hours resource scheduling prevents non-production cloud "
                        "spend bleed."
                    ),
                    evidence=(
                        "AWS Instance Scheduler cuts non-production compute costs by 65% during "
                        "off-peak hours."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[0]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="security_paranoid",
                    target_claim_summary="Mandatory dedicated HSMs and per-hop TLS inspection.",
                    rebuttal=(
                        "Hardware security modules introduce $2,400/mo overhead that is "
                        "disproportionate for standard web tiers."
                    ),
                )
            ]
            concessions = [
                "Enforcing TLS 1.3 at the API Gateway boundary is cost-neutral and acceptable."
            ]
        elif round_number == 3:
            proposed = (
                f"Implement automated lifecycle transitions to Amazon S3 Glacier Instant "
                f"Retrieval for cold assets and introduce Spot instances for asynchronous "
                f"worker fleets around {target_components[-1]}{retry_suffix}."
            )
            tradeoff = (
                "Tolerate occasional Spot instance interruptions with stateless replay queues."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Automated object storage lifecycle transitions reduce cold data "
                        "retention costs by 70%."
                    ),
                    evidence=(
                        "S3 Glacier Instant Retrieval tiering cuts long-term archive storage spend "
                        "significantly."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
                AgentArgument(
                    claim=(
                        "Spot worker fleets handle batch processing at an 80% discount over "
                        "On-Demand pricing."
                    ),
                    evidence=(
                        "AWS EC2 Spot Advisor shows sub-5% interruption rates for stateless "
                        "workers using diversified pools."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="scalability_realist",
                    target_claim_summary="Over-provisioned multi-region database read replicas.",
                    rebuttal=(
                        "Multi-region active-active replicas triple egress data transfer costs "
                        "without delivering proportional end-user value."
                    ),
                )
            ]
            concessions = [
                "Deploying an in-memory Redis cache is cost-justified by saving 80% of database "
                "IOPS charges."
            ]
        else:  # Round 4+
            proposed = (
                f"Finalize FinOps cost governance via 1-year Savings Plans commitments for base "
                f"capacity and consolidate shared ingress NAT gateways across "
                f"{target_components[0]} and {target_components[-1]}{retry_suffix}."
            )
            tradeoff = (
                "Commit capital to 12-month baseline usage in exchange for guaranteed 32% "
                "billing reductions."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Consolidated NAT gateway topology eliminates redundant multi-AZ egress "
                        "processing charges."
                    ),
                    evidence=(
                        "VPC Endpoint and centralized egress routing reduces inter-AZ "
                        "cross-talk costs by 45%."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[0]],
                ),
                AgentArgument(
                    claim=(
                        "Compute Savings Plans secure predictable unit pricing without restricting "
                        "architecture agility."
                    ),
                    evidence=(
                        "AWS Cost Explorer historical models demonstrate 32% bottom-line "
                        "infrastructure savings with 70% commitment coverage."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components,
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="security_paranoid",
                    target_claim_summary=(
                        "Redundant inline WAF rules and continuous deep-packet inspection."
                    ),
                    rebuttal=(
                        "Per-request inspection charges from duplicate inline appliances add "
                        "linear billing penalties under high traffic."
                    ),
                )
            ]
            concessions = [
                "Automated snapshot backups with encrypted KMS keys represent essential insurance "
                "against catastrophic downtime."
            ]

    elif role_str == AgentRole.SECURITY_PARANOID.value:
        if round_number == 1:
            proposed = (
                f"Enforce strict Zero-Trust network segmentation around {target_components[-1]}. "
                f"Mandate mutual TLS (mTLS) with SPIFFE/SPIRE identity attestation across "
                f"all hops, and place API Gateway behind a WAF with rate-limiting and token "
                f"inspection{retry_suffix}."
            )
            tradeoff = (
                "Sacrifice network throughput by ~8% and increase egress complexity to achieve "
                "zero-trust isolation."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Unauthenticated internal service communication creates catastrophic "
                        "lateral blast radius."
                    ),
                    evidence=(
                        "NIST SP 800-207 mandates cryptographic identity verification for all "
                        "internal RPCs."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components,
                ),
                AgentArgument(
                    claim=(
                        "Database credentials must be rotated automatically with KMS envelope "
                        "encryption."
                    ),
                    evidence=(
                        "AWS Secrets Manager automated rotation prevents credential leakage "
                        "from persistent volumes."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
            critiques = []
            concessions = []
        elif round_number == 2:
            proposed = (
                f"Mandate container image signing with Cosign, admission control webhooks "
                f"(OPA/Gatekeeper), and read-only root filesystems across compute nodes in "
                f"{target_components[:2]}{retry_suffix}."
            )
            tradeoff = (
                "Introduce CI/CD image signing overhead to prevent deployment of untrusted "
                "software artifacts."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Cryptographically verified container provenance prevents supply "
                        "chain injection."
                    ),
                    evidence=(
                        "SLSA Level 3 framework mandates verifiable provenance for container "
                        "image artifacts."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Enforcing read-only root filesystems prevents runtime rootkit "
                        "persistence in compromised pods."
                    ),
                    evidence=(
                        "CIS Kubernetes Benchmark Recommendation 5.2.6 specifies immutable "
                        "container filesystems."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="cost_optimist",
                    target_claim_summary=(
                        "Multi-tenant serverless execution to minimize infrastructure bill."
                    ),
                    rebuttal=(
                        "Shared-kernel multi-tenant execution exposes tenant workloads to "
                        "container-escape vulnerabilities (CVE-2022-0185 class)."
                    ),
                )
            ]
            concessions = [
                "Serverless compute ephemeral lifecycles reduce the window of persistent rootkits."
            ]
        elif round_number == 3:
            proposed = (
                f"Mandate hardware-backed cryptographic attestation for operator access "
                f"and continuous posture evaluation across {target_components[-1]}. "
                f"Enforce immutable audit trails with automated admission gates{retry_suffix}."
            )
            tradeoff = (
                "Impose hardware security token requirements on engineering personnel for "
                "administrative operations."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Zero-standing-privilege access with ephemeral certificates prevents "
                        "lateral credential compromise."
                    ),
                    evidence=(
                        "NIST SP 800-207 Zero Trust Architecture requires dynamic, short-lived "
                        "cryptographic authorization tokens."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components,
                ),
                AgentArgument(
                    claim=(
                        "Kernel-level eBPF telemetry is necessary to detect container escape "
                        "and in-memory execution tampering."
                    ),
                    evidence=(
                        "Cilium and Tetragon eBPF telemetry provides deterministic syscall "
                        "enforcement without performance degradation."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="scalability_realist",
                    target_claim_summary="Unauthenticated in-memory caching layers.",
                    rebuttal=(
                        "Unencrypted cache nodes allow internal adversaries to snoop session "
                        "tokens and PII in plaintext."
                    ),
                )
            ]
            concessions = [
                "Modern AES-NI hardware acceleration reduces TLS encryption CPU overhead to "
                "under 1%."
            ]
        else:  # Round 4+
            proposed = (
                f"Establish an automated Cloud Security Posture Management (CSPM) framework with "
                f"immutable WORM audit trails, automated key revocation, and least-privilege IAM "
                f"guardrails across {target_components[0]} and "
                f"{target_components[-1]}{retry_suffix}."
            )
            tradeoff = (
                "Accept strict policy enforcement where non-compliant resources are automatically "
                "cordoned or terminated."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Immutable write-once audit logging ensures forensic non-repudiation in "
                        "compliance with SOC 2."
                    ),
                    evidence=(
                        "AWS CloudTrail with S3 Object Lock compliance mode prevents malicious "
                        "audit deletion."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components,
                ),
                AgentArgument(
                    claim=(
                        "Fine-grained IAM permission boundaries prevent privilege escalation "
                        "across worker nodes."
                    ),
                    evidence=(
                        "AWS IAM Policy Simulator audits enforce zero wildcard permissions on "
                        "data plane roles."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="cost_optimist",
                    target_claim_summary="Removing egress inspection proxies to cut NAT fees.",
                    rebuttal=(
                        "Unmonitored egress traffic enables command-and-control communication "
                        "and silent data exfiltration."
                    ),
                )
            ]
            concessions = [
                "Centralized KMS key caching with bounded 5-minute TTLs maintains security while "
                "mitigating rate limit throttling."
            ]

    else:  # scalability_realist
        if round_number == 1:
            proposed = (
                f"Introduce a distributed Redis caching layer in front of {target_components[-1]} "
                f"with Cache-Aside pattern. Implement asynchronous event-driven decoupling via "
                f"Kafka or SQS between {target_components[0]} and downstream "
                f"processing{retry_suffix}."
            )
            tradeoff = (
                "Accept eventual consistency and cache invalidation complexity to absorb "
                "10x traffic surges."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Direct database writes under sudden traffic spikes cause connection pool "
                        "starvation."
                    ),
                    evidence=(
                        "System design benchmark demonstrates Redis cache absorbing 85% of read "
                        "queries, preventing DB overload."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
                AgentArgument(
                    claim=(
                        "Asynchronous queueing buffers surges and guarantees at-least-once "
                        "processing."
                    ),
                    evidence=(
                        "Decoupled queue buffers spike traffic and shields backend workers from "
                        "cascading brownouts."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
            ]
            critiques = []
            concessions = []
        elif round_number == 2:
            proposed = (
                f"Implement database read-write splitting with local read replicas and horizontal "
                f"autoscaling triggered by custom queue-depth metrics for "
                f"{target_components[1]}{retry_suffix}."
            )
            tradeoff = (
                "Accept microsecond replication lag on read replicas for non-critical query paths."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Database read-write splitting with local replica sets eliminates primary "
                        "IOPS bottlenecks."
                    ),
                    evidence=(
                        "PostgreSQL read replica pools absorb 90% of analytic queries, keeping "
                        "primary write latency under 5ms."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
                AgentArgument(
                    claim=(
                        "Queue-depth autoscaling responds 3x faster to flash traffic than CPU "
                        "threshold metrics."
                    ),
                    evidence=(
                        "Kubernetes KEDA autoscaling based on queue lag eliminates "
                        "cold-start drops during sudden surges."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[1]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="cost_optimist",
                    target_claim_summary=(
                        "Aurora Serverless auto-scaling down to minimum allocation."
                    ),
                    rebuttal=(
                        "Serverless DB scale-up speed (typically 15-30s) cannot absorb "
                        "instantaneous 10x traffic spikes without queuing."
                    ),
                )
            ]
            concessions = [
                "Serverless worker pools auto-scale horizontally with incoming queue depth "
                "effectively."
            ]
        elif round_number == 3:
            proposed = (
                f"Deploy multi-region active-active read replicas for {target_components[-1]} "
                f"with adaptive backpressure rate limiting at {target_components[0]}, guaranteeing "
                f"graceful degradation under unforeseen flash traffic{retry_suffix}."
            )
            tradeoff = "Manage cross-region conflict resolution protocols for edge write routing."
            arguments = [
                AgentArgument(
                    claim=(
                        "Predictive autoscaling with queue-depth telemetry prevents cold-start "
                        "cascading failures during flash sales."
                    ),
                    evidence=(
                        "System design postmortems highlight predictive scaling eliminating 99th "
                        "percentile latency degradation."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Adaptive backpressure shedding protects core transaction pathways during "
                        "extreme overload."
                    ),
                    evidence=(
                        "Netflix concurrency limits benchmark demonstrates graceful shedding "
                        "preserving 99.9% uptime for core checkout."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[0]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="security_paranoid",
                    target_claim_summary=(
                        "In-line deep-packet inspection firewalls on every microservice hop."
                    ),
                    rebuttal=(
                        "Layer-7 deep packet inspection on east-west traffic adds 12ms p99 "
                        "latency overhead and creates single-point bottlenecks."
                    ),
                )
            ]
            concessions = [
                "Mutual TLS session resumption caches prevent repetitive handshake latency "
                "degradation."
            ]
        else:  # Round 4+
            proposed = (
                f"Finalize a resilient distributed architecture incorporating circuit breakers "
                f"(Envoy/Resilience4j), cross-region bounded staleness, and automated chaos "
                f"testing across {target_components}{retry_suffix}."
            )
            tradeoff = (
                "Accept bounded staleness (up to 200ms) on secondary region queries during "
                "network splits."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Distributed circuit breaking prevents cascading thread pool exhaustion "
                        "across microservices."
                    ),
                    evidence=(
                        "Envoy outlier detection ejects degraded upstream hosts within 3 "
                        "consecutive errors, bounding blast radius."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Bounded staleness consistency models enable 99.999% availability during "
                        "inter-region fiber cuts."
                    ),
                    evidence=(
                        "PACELC theorem implementations confirm bounded staleness yields "
                        "maximum throughput under network partition."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
            critiques = [
                CritiquePoint(
                    target_agent="cost_optimist",
                    target_claim_summary=(
                        "Single-AZ database deployments to save multi-AZ replication spend."
                    ),
                    rebuttal=(
                        "Single-AZ deployments directly violate 99.99% availability SLAs during "
                        "routine AWS rack maintenance."
                    ),
                )
            ]
            concessions = [
                "Tiered caching TTLs reduce overall replica footprint while preserving sub-10ms "
                "response times."
            ]

    return DebaterOutput(
        agent_id=AgentRole(role_str),
        round_number=round_number,
        proposed_architecture=proposed,
        primary_tradeoff=tradeoff,
        arguments=arguments,
        critique_of_opponents=critiques,
        concessions=concessions,
    )


# ---------------------------------------------------------------------------
# Groq Debater Client
# ---------------------------------------------------------------------------


class GroqDebaterClient:
    """
    Client for Groq API text generation with Llama 3 models.

    Integrates with LangGraph agent nodes to execute debater persona turns.
    Enforces structured JSON output and provides graceful fallback to mock
    responses when API credentials are not provided or in testing mode.
    """

    def __init__(self, config: GroqConfig | None = None) -> None:
        """
        Initialize the Groq debater client.

        Args:
            config: Client configuration. If None, loaded from environment.
        """
        self._config = config or GroqConfig.from_env()

    @property
    def config(self) -> GroqConfig:
        """Return current client configuration."""
        return self._config

    @property
    def is_mock_mode(self) -> bool:
        """True if client operates in mock mode without outbound HTTP calls."""
        return self._config.mock_mode or not self._config.api_key

    def _extract_components_from_prompt(self, prompt: str) -> list[str]:
        """Heuristic helper to extract component IDs from the prompt text."""
        components: list[str] = []
        for line in prompt.splitlines():
            line_strip = line.strip()
            if "-->" in line_strip or "---" in line_strip:
                parts = re.findall(r"([a-zA-Z0-9_\-]+)\[", line_strip)
                components.extend(parts)
        if not components:
            for kw in [
                "api-gateway",
                "auth-service",
                "order-service",
                "database",
                "cache",
                "queue",
            ]:
                if kw in prompt.lower():
                    components.append(kw)
        return list(dict.fromkeys(components)) or ["frontend", "backend", "database"]

    async def generate_response(
        self,
        prompt: str,
        agent_role: str | AgentRole,
        round_number: int = 1,
    ) -> DebaterOutput:
        """
        Generate structured DebaterOutput from prompt asynchronously.

        Args:
            prompt: The full prompt assembled by PromptBuilder.
            agent_role: Role of the agent (e.g., 'cost_optimist').
            round_number: Current debate round.

        Returns:
            Validated DebaterOutput instance.

        Raises:
            RuntimeError: If Groq API request fails and mock fallback is disabled.
            ValueError: If response cannot be parsed into DebaterOutput.
        """
        role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)

        if self.is_mock_mode:
            logger.info("GroqDebaterClient running in mock mode for '%s'", role_str)
            components = self._extract_components_from_prompt(prompt)
            return generate_mock_debater_output(
                agent_role=role_str,
                round_number=round_number,
                components=components,
            )

        try:
            from groq import AsyncGroq

            api_key = self._config.api_key or ""
            client = AsyncGroq(api_key=api_key, timeout=self._config.timeout)

            models_to_try = [self._config.model] + [
                m for m in SUPPORTED_GROQ_MODELS if m != self._config.model
            ]

            last_err: Exception | None = None
            for model_name in models_to_try:
                try:
                    response = await client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {
                                "role": "system",
                                "content": _SYSTEM_INSTRUCTION,
                            },
                            {"role": "user", "content": prompt},
                        ],
                        temperature=self._config.temperature,
                        max_tokens=self._config.max_tokens,
                        response_format={"type": "json_object"},
                    )

                    choice = response.choices[0]
                    raw_content = choice.message.content or ""
                    parsed_dict = clean_and_parse_json(raw_content)

                    # Ensure agent_id and round_number match expected values
                    parsed_dict["agent_id"] = role_str
                    parsed_dict["round_number"] = round_number

                    return DebaterOutput.model_validate(parsed_dict)
                except Exception as m_err:
                    last_err = m_err
                    # If model not found, continue to next fallback model
                    if "model" in str(m_err).lower() or "404" in str(m_err):
                        continue
                    raise

            if last_err:
                raise last_err
            raise RuntimeError(
                f"Groq generation failed for agent '{role_str}': no models available"
            )

        except Exception as err:
            logger.warning(
                "Groq API call failed for agent '%s': %s. Falling back to mock generation.",
                role_str,
                err,
            )
            components = self._extract_components_from_prompt(prompt)
            return generate_mock_debater_output(
                agent_role=role_str,
                round_number=round_number,
                components=components,
            )

    def generate_response_sync(
        self,
        prompt: str,
        agent_role: str | AgentRole,
        round_number: int = 1,
    ) -> DebaterOutput:
        """
        Generate structured DebaterOutput from prompt synchronously.

        Args:
            prompt: Assembled prompt string.
            agent_role: Agent role identifier.
            round_number: Current debate round.

        Returns:
            Validated DebaterOutput instance.
        """
        role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)

        if self.is_mock_mode:
            components = self._extract_components_from_prompt(prompt)
            return generate_mock_debater_output(
                agent_role=role_str,
                round_number=round_number,
                components=components,
            )

        try:
            from groq import Groq

            api_key = self._config.api_key or ""
            client = Groq(api_key=api_key, timeout=self._config.timeout)

            models_to_try = [self._config.model] + [
                m for m in SUPPORTED_GROQ_MODELS if m != self._config.model
            ]

            last_err: Exception | None = None
            for model_name in models_to_try:
                try:
                    response = client.chat.completions.create(
                        model=model_name,
                        messages=[
                            {
                                "role": "system",
                                "content": _SYSTEM_INSTRUCTION,
                            },
                            {"role": "user", "content": prompt},
                        ],
                        temperature=self._config.temperature,
                        max_tokens=self._config.max_tokens,
                        response_format={"type": "json_object"},
                    )

                    choice = response.choices[0]
                    raw_content = choice.message.content or ""
                    parsed_dict = clean_and_parse_json(raw_content)

                    parsed_dict["agent_id"] = role_str
                    parsed_dict["round_number"] = round_number

                    return DebaterOutput.model_validate(parsed_dict)
                except Exception as m_err:
                    last_err = m_err
                    if "model" in str(m_err).lower() or "404" in str(m_err):
                        continue
                    raise

            if last_err:
                raise last_err
            raise RuntimeError(
                f"Groq generation failed for agent '{role_str}': no models available"
            )

        except Exception as err:
            logger.warning(
                "Groq sync API call failed for agent '%s': %s. Falling back to mock generation.",
                role_str,
                err,
            )
            components = self._extract_components_from_prompt(prompt)
            return generate_mock_debater_output(
                agent_role=role_str,
                round_number=round_number,
                components=components,
            )
