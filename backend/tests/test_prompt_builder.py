"""
tests/test_prompt_builder.py

Unit tests for the PromptBuilder and convenience functions (Phase 6).
Validates prompt assembly, section structure, context injection,
and the persona registry/lookup system.
"""

from __future__ import annotations

import pytest

from core.agents.base_persona import (
    PromptBuilder,
    build_agent_prompt,
    get_all_persona_configs,
    get_persona_config_by_role,
)
from models.persona_schemas import PersonaType

# ---------------------------------------------------------------------------
# Persona Registry Tests
# ---------------------------------------------------------------------------


class TestPersonaRegistry:
    """Tests for the persona config registry and lookup functions."""

    def test_get_all_returns_three_configs(self) -> None:
        configs = get_all_persona_configs()
        assert len(configs) == 3

    def test_get_all_returns_unique_types(self) -> None:
        configs = get_all_persona_configs()
        types = {c.persona_type for c in configs}
        expected = {
            PersonaType.COST_OPTIMIST,
            PersonaType.SECURITY_PARANOID,
            PersonaType.SCALABILITY_REALIST,
        }
        assert types == expected

    def test_lookup_by_role_cost_optimist(self) -> None:
        config = get_persona_config_by_role("cost_optimist")
        assert config.persona_type == PersonaType.COST_OPTIMIST

    def test_lookup_by_role_security_paranoid(self) -> None:
        config = get_persona_config_by_role("security_paranoid")
        assert config.persona_type == PersonaType.SECURITY_PARANOID

    def test_lookup_by_role_scalability_realist(self) -> None:
        config = get_persona_config_by_role("scalability_realist")
        assert config.persona_type == PersonaType.SCALABILITY_REALIST

    def test_lookup_invalid_role_raises(self) -> None:
        with pytest.raises(ValueError, match="Unknown agent role"):
            get_persona_config_by_role("nonexistent_agent")

    def test_lookup_judge_role_raises(self) -> None:
        """Judge is not a debater — it should not be in the persona registry."""
        with pytest.raises(ValueError, match="Unknown agent role"):
            get_persona_config_by_role("judge")


# ---------------------------------------------------------------------------
# PromptBuilder Tests
# ---------------------------------------------------------------------------


class TestPromptBuilder:
    """Tests for the PromptBuilder class."""

    def _get_builder(self, role: str = "cost_optimist") -> PromptBuilder:
        config = get_persona_config_by_role(role)
        return PromptBuilder(config)

    def test_builder_stores_config(self) -> None:
        builder = self._get_builder()
        assert builder.config.persona_type == PersonaType.COST_OPTIMIST

    def test_build_returns_string(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(architecture_description="A simple web app")
        assert isinstance(prompt, str)
        assert len(prompt) > 100

    def test_build_contains_identity_section(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(architecture_description="A web app")
        assert "IDENTITY" in prompt
        assert builder.config.display_name in prompt

    def test_build_contains_architecture_section(self) -> None:
        builder = self._get_builder()
        arch_desc = "graph TD\n  A[API Gateway] --> B[Backend]"
        prompt = builder.build(architecture_description=arch_desc)
        assert "ARCHITECTURE UNDER ANALYSIS" in prompt
        assert arch_desc in prompt

    def test_build_round_1_no_history(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(
            architecture_description="A web app",
            round_number=1,
        )
        assert "Round 1" in prompt
        assert "DEBATE HISTORY" not in prompt
        assert "Round 1" in prompt

    def test_build_round_2_with_history(self) -> None:
        builder = self._get_builder()
        history = [
            {
                "agent_id": "security_paranoid",
                "round_number": 1,
                "content": "mTLS is essential for all service-to-service communication.",
            }
        ]
        prompt = builder.build(
            architecture_description="A web app",
            debate_history=history,
            round_number=2,
        )
        assert "DEBATE HISTORY" in prompt
        assert "security_paranoid" in prompt
        assert "mTLS is essential" in prompt
        assert "Round 2" in prompt

    def test_build_with_rag_context(self) -> None:
        builder = self._get_builder()
        rag_context = [
            {
                "source_document": "AWS WAF Cost Optimization",
                "chunk_text": "Right-sizing is the most effective cost optimization strategy.",
                "relevance_score": 0.92,
            }
        ]
        prompt = builder.build(
            architecture_description="A web app",
            rag_context=rag_context,
        )
        assert "REFERENCE DOCUMENTATION" in prompt
        assert "Right-sizing" in prompt
        assert "0.92" in prompt

    def test_build_contains_task_section(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(
            architecture_description="A web app",
            round_number=1,
            max_rounds=3,
        )
        assert "TASK" in prompt
        assert "DebaterOutput" in prompt
        assert "agent_id" in prompt

    def test_build_task_section_round_1_rules(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(
            architecture_description="A web app",
            round_number=1,
        )
        assert "Round 1" in prompt
        assert "no debate history" in prompt.lower()

    def test_build_task_section_round_2_critique_required(self) -> None:
        builder = self._get_builder()
        history = [{"agent_id": "security_paranoid", "round_number": 1, "content": "Test"}]
        prompt = builder.build(
            architecture_description="A web app",
            debate_history=history,
            round_number=2,
        )
        assert "critique" in prompt.lower()

    def test_build_contains_analysis_priorities(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(architecture_description="A web app")
        assert "ANALYSIS PRIORITIES" in prompt

    def test_build_contains_json_output_format(self) -> None:
        builder = self._get_builder()
        prompt = builder.build(architecture_description="A web app")
        assert "proposed_architecture" in prompt
        assert "primary_tradeoff" in prompt
        assert "arguments" in prompt

    def test_build_all_three_personas(self) -> None:
        """Ensure all three personas produce valid prompts."""
        for role in ["cost_optimist", "security_paranoid", "scalability_realist"]:
            builder = self._get_builder(role)
            prompt = builder.build(
                architecture_description="A microservice architecture",
                round_number=1,
            )
            assert len(prompt) > 200
            assert "IDENTITY" in prompt
            assert "ARCHITECTURE UNDER ANALYSIS" in prompt
            assert "TASK" in prompt


# ---------------------------------------------------------------------------
# Convenience Function Tests
# ---------------------------------------------------------------------------


class TestBuildAgentPrompt:
    """Tests for the build_agent_prompt convenience function."""

    def test_build_cost_optimist_prompt(self) -> None:
        prompt = build_agent_prompt(
            agent_role="cost_optimist",
            architecture_description="A three-tier web app",
        )
        assert "Cost-Optimist" in prompt
        assert "three-tier" in prompt

    def test_build_security_paranoid_prompt(self) -> None:
        prompt = build_agent_prompt(
            agent_role="security_paranoid",
            architecture_description="A microservice mesh",
        )
        assert "Security-Paranoid" in prompt
        assert "microservice mesh" in prompt

    def test_build_scalability_realist_prompt(self) -> None:
        prompt = build_agent_prompt(
            agent_role="scalability_realist",
            architecture_description="An event-driven pipeline",
        )
        assert "Scalability-Realist" in prompt
        assert "event-driven" in prompt

    def test_build_with_full_context(self) -> None:
        prompt = build_agent_prompt(
            agent_role="cost_optimist",
            architecture_description="A web app",
            rag_context=[
                {
                    "source_document": "Test doc",
                    "chunk_text": "Some relevant content.",
                    "relevance_score": 0.8,
                }
            ],
            debate_history=[
                {
                    "agent_id": "security_paranoid",
                    "round_number": 1,
                    "content": "Encrypt everything.",
                }
            ],
            round_number=2,
            max_rounds=3,
        )
        assert "REFERENCE DOCUMENTATION" in prompt
        assert "DEBATE HISTORY" in prompt
        assert "Round 2 of 3" in prompt

    def test_invalid_role_raises(self) -> None:
        with pytest.raises(ValueError):
            build_agent_prompt(
                agent_role="invalid_role",
                architecture_description="A web app",
            )
