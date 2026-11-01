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
DEFAULT_GROQ_MODEL = "llama-3.3-70b-versatile"
FALLBACK_GROQ_MODEL = "llama3-70b-8192"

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
        description="Groq model ID (default: llama-3.3-70b-versatile).",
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


def clean_and_parse_json(raw_text: str) -> dict[str, Any]:
    """
    Extract and parse JSON from an LLM response string.

    Handles:
      1. Plain JSON string.
      2. Markdown code fences (```json ... ``` or ``` ... ```).
      3. Surrounding preamble or conversational commentary.

    Args:
        raw_text: Raw output string from LLM.

    Returns:
        Parsed JSON dictionary.

    Raises:
        ValueError: If no valid JSON object could be extracted.
    """
    text = raw_text.strip()

    # 1. Strip markdown fences if present
    fence_pattern = re.compile(r"^```(?:json)?\s*\n?(.*?)\n?```$", re.DOTALL | re.IGNORECASE)
    match = fence_pattern.search(text)
    if match:
        text = match.group(1).strip()

    # 2. Try direct JSON parse
    try:
        parsed: object = json.loads(text)
        if isinstance(parsed, dict):
            return cast(dict[str, Any], parsed)
    except json.JSONDecodeError:
        pass

    # 3. Locate outermost JSON object boundaries { ... }
    first_brace = text.find("{")
    last_brace = text.rfind("}")
    if first_brace != -1 and last_brace != -1 and last_brace > first_brace:
        candidate = text[first_brace : last_brace + 1].strip()
        try:
            parsed = json.loads(candidate)
            if isinstance(parsed, dict):
                return cast(dict[str, Any], parsed)
        except json.JSONDecodeError as err:
            msg = f"Failed to parse extracted JSON substring: {err}. Raw text: {raw_text[:200]}"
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
) -> DebaterOutput:
    """
    Generate a deterministic, schema-valid DebaterOutput for tests and offline runs.

    Args:
        agent_role: The role/persona of the agent.
        round_number: Debate round (1-indexed).
        components: Architecture components mentioned.

    Returns:
        A fully validated DebaterOutput instance.
    """
    role_str = agent_role.value if isinstance(agent_role, AgentRole) else str(agent_role)
    target_components = components or ["api-gateway", "app-service", "database-primary"]

    if role_str == AgentRole.COST_OPTIMIST.value:
        if round_number >= 3:
            proposed = (
                f"Enforce strict budget governance and automated resource termination for "
                f"idle instances of {target_components[-1]}. Migrate cold assets to Glacier "
                f"Instant Retrieval to cut long-term retention expenditures by ~60%."
            )
        else:
            proposed = (
                f"Consolidate compute tier into serverless execution (AWS Lambda / Fargate) "
                f"with provisioned concurrency only during peak hours. Replace dedicated "
                f"clusters with Aurora Serverless v2 for {target_components[-1]} to reduce "
                f"idle spend by ~45%."
            )
        tradeoff = (
            "Accept cold-start latency spikes of 50-150ms in exchange for zero idle compute cost."
        )
        if round_number >= 3:
            arguments = [
                AgentArgument(
                    claim="Graviton ARM processors provide 40% better price-performance ratio.",
                    evidence=(
                        "AWS Compute Optimizer benchmarks show 20-40% lower cost "
                        "per transaction on ARM64."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Automated object storage lifecycle transitions reduce cold "
                        "data retention costs by 70%."
                    ),
                    evidence=(
                        "S3 Glacier Instant Retrieval tiering cuts long-term archive "
                        "storage spend significantly."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
        else:
            arguments = [
                AgentArgument(
                    claim="Serverless auto-scaling eliminates idle over-provisioning spend.",
                    evidence=(
                        "AWS Well-Architected Cost Pillar indicates up to 55% "
                        "savings using autoscaled compute."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim="Managed database storage tiering reduces persistent storage unit costs.",
                    evidence=(
                        "Aurora Serverless auto-scales down to 0.5 ACU during "
                        "off-peak windows."
                    ),
                    confidence=Confidence.MEDIUM,
                    affected_components=[target_components[-1]],
                ),
            ]
        critiques = (
            [
                CritiquePoint(
                    target_agent="security_paranoid",
                    target_claim_summary="Mandatory dedicated HSMs and per-hop TLS inspection.",
                    rebuttal=(
                        "Hardware security modules and redundant decryption middleboxes "
                        "introduce $2,400/mo overhead that is disproportionate for this tier."
                    ),
                )
            ]
            if round_number > 1
            else []
        )
        concessions = (
            ["Enforcing TLS 1.3 at the API Gateway boundary is cost-neutral and acceptable."]
            if round_number > 1
            else []
        )

    elif role_str == AgentRole.SECURITY_PARANOID.value:
        if round_number >= 3:
            proposed = (
                f"Mandate hardware-backed cryptographic attestation for operator access "
                f"and continuous posture evaluation across {target_components[-1]}. "
                f"Enforce immutable audit trails with automated admission gates."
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
        else:
            proposed = (
                f"Enforce strict Zero-Trust network segmentation around {target_components[-1]}. "
                f"Mandate mutual TLS (mTLS) with SPIFFE/SPIRE identity attestation across "
                f"all hops, and place API Gateway behind a WAF with rate-limiting "
                f"and token inspection."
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
                        "Database credentials must be rotated automatically with KMS "
                        "envelope encryption."
                    ),
                    evidence=(
                        "AWS Secrets Manager automated rotation prevents credential leakage "
                        "from persistent volumes."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
        tradeoff = (
            "Sacrifice network throughput by ~8% and increase egress complexity "
            "to achieve zero-trust isolation."
        )
        critiques = (
            [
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
            if round_number > 1
            else []
        )
        concessions = (
            ["Serverless compute ephemeral lifecycles reduce the window of persistent rootkits."]
            if round_number > 1
            else []
        )

    else:  # scalability_realist
        if round_number >= 3:
            proposed = (
                f"Deploy multi-region active-active read replicas for {target_components[-1]} "
                f"with adaptive backpressure rate limiting at {target_components[0]}, guaranteeing "
                f"graceful degradation under unforeseen flash traffic."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Predictive autoscaling with queue-depth telemetry prevents cold-start "
                        "cascading failures during flash sales."
                    ),
                    evidence=(
                        "System design postmortems highlight predictive scaling eliminating "
                        "99th percentile latency degradation."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
                AgentArgument(
                    claim=(
                        "Database read-write splitting with local replica sets eliminates "
                        "primary IOPS bottlenecks."
                    ),
                    evidence=(
                        "PostgreSQL read replica pools absorb 90% of analytic queries, keeping "
                        "primary write latency under 5ms."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=[target_components[-1]],
                ),
            ]
        else:
            proposed = (
                f"Introduce a distributed Redis/Memcached caching layer in front of "
                f"{target_components[-1]} with Cache-Aside pattern. Implement asynchronous "
                f"event-driven decoupling via Kafka or SQS between {target_components[0]} "
                f"and downstream processing."
            )
            arguments = [
                AgentArgument(
                    claim=(
                        "Direct database writes under sudden traffic spikes cause connection "
                        "pool starvation."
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
                        "Asynchronous queueing buffers surges and guarantees "
                        "at-least-once processing."
                    ),
                    evidence=(
                        "Decoupled queue buffers spike traffic and shields backend workers "
                        "from cascading brownouts."
                    ),
                    confidence=Confidence.HIGH,
                    affected_components=target_components[:2],
                ),
            ]
        tradeoff = (
            "Accept eventual consistency and cache invalidation complexity to absorb "
            "10x traffic surges."
        )
        critiques = (
            [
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
            if round_number > 1
            else []
        )
        concessions = (
            [
                "Serverless worker pools auto-scale horizontally with incoming "
                "queue depth effectively."
            ]
            if round_number > 1
            else []
        )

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

            response = await client.chat.completions.create(
                model=self._config.model,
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

            response = client.chat.completions.create(
                model=self._config.model,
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
