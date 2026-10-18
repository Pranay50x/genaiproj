"""
tests/test_scalability_realist.py

Unit tests for the Scalability-Realist agent persona (Phase 6).
Validates the persona config, system prompt content, scoring rubric,
penalty/reward patterns, and RAG query hints.
"""

from __future__ import annotations

from core.agents.scalability_realist import (
    SCALABILITY_REALIST_SYSTEM_PROMPT,
    get_scalability_realist_config,
)
from models.persona_schemas import AnalysisDimension, PersonaType


class TestScalabilityRealistConfig:
    """Tests for the Scalability-Realist persona configuration."""

    def test_persona_type(self) -> None:
        config = get_scalability_realist_config()
        assert config.persona_type == PersonaType.SCALABILITY_REALIST

    def test_display_name(self) -> None:
        config = get_scalability_realist_config()
        assert config.display_name == "Scalability-Realist Agent"

    def test_tagline_not_empty(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.tagline) > 10

    def test_system_prompt_length(self) -> None:
        assert len(SCALABILITY_REALIST_SYSTEM_PROMPT) > 500

    def test_system_prompt_contains_identity(self) -> None:
        assert "Scalability-Realist Agent" in SCALABILITY_REALIST_SYSTEM_PROMPT

    def test_system_prompt_mentions_10x_traffic(self) -> None:
        assert "10x" in SCALABILITY_REALIST_SYSTEM_PROMPT

    def test_system_prompt_enforces_spof_elimination(self) -> None:
        prompt_lower = SCALABILITY_REALIST_SYSTEM_PROMPT.lower()
        assert "single point of failure" in prompt_lower or "spof" in prompt_lower

    def test_system_prompt_mandates_caching(self) -> None:
        prompt_lower = SCALABILITY_REALIST_SYSTEM_PROMPT.lower()
        assert "caching" in prompt_lower or "cache" in prompt_lower
        assert "redis" in prompt_lower

    def test_system_prompt_requires_circuit_breakers(self) -> None:
        assert "circuit breaker" in SCALABILITY_REALIST_SYSTEM_PROMPT.lower()

    def test_system_prompt_mentions_horizontal_scaling(self) -> None:
        assert "horizontal" in SCALABILITY_REALIST_SYSTEM_PROMPT.lower()

    def test_system_prompt_mentions_opponents(self) -> None:
        assert "Cost-Optimist Agent" in SCALABILITY_REALIST_SYSTEM_PROMPT
        assert "Security-Paranoid Agent" in SCALABILITY_REALIST_SYSTEM_PROMPT

    def test_system_prompt_mentions_latency_targets(self) -> None:
        assert "p99" in SCALABILITY_REALIST_SYSTEM_PROMPT.lower()
        assert "200ms" in SCALABILITY_REALIST_SYSTEM_PROMPT

    def test_system_prompt_mentions_downtime_costs(self) -> None:
        assert "downtime" in SCALABILITY_REALIST_SYSTEM_PROMPT.lower()

    def test_analysis_priorities_not_empty(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.analysis_priorities) >= 5

    def test_analysis_priorities_start_with_spof(self) -> None:
        config = get_scalability_realist_config()
        first_priority = config.analysis_priorities[0].lower()
        assert "single point of failure" in first_priority or "spof" in first_priority

    def test_scoring_rubric_weights_sum(self) -> None:
        config = get_scalability_realist_config()
        total = sum(w.weight for w in config.scoring_rubric)
        assert abs(total - 1.0) < 0.01, f"Weights sum to {total}, expected ~1.0"

    def test_availability_is_highest_weight(self) -> None:
        config = get_scalability_realist_config()
        avail_weight = next(
            w for w in config.scoring_rubric if w.dimension == AnalysisDimension.AVAILABILITY
        )
        for other in config.scoring_rubric:
            if other.dimension != AnalysisDimension.AVAILABILITY:
                assert avail_weight.weight >= other.weight

    def test_has_penalty_patterns(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.penalty_patterns) >= 4

    def test_penalty_patterns_have_spof(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "single-point-of-failure" in pattern_names

    def test_penalty_patterns_have_sync_chain(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "synchronous-dependency-chain" in pattern_names

    def test_penalty_patterns_have_missing_circuit_breaker(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "missing-circuit-breaker" in pattern_names

    def test_has_reward_patterns(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.reward_patterns) >= 4

    def test_reward_patterns_have_multi_az(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "multi-az-deployment" in pattern_names

    def test_reward_patterns_have_event_driven(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "event-driven-architecture" in pattern_names

    def test_reward_patterns_have_graceful_degradation(self) -> None:
        config = get_scalability_realist_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "graceful-degradation" in pattern_names

    def test_has_rag_query_hints(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.rag_query_hints) >= 3

    def test_rag_hints_cover_core_topics(self) -> None:
        config = get_scalability_realist_config()
        topics = {hint.topic for hint in config.rag_query_hints}
        assert "high availability" in topics
        assert "caching strategies" in topics
        assert "horizontal scaling" in topics

    def test_has_critique_focus_areas(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.critique_focus_areas) >= 3

    def test_has_concession_triggers(self) -> None:
        config = get_scalability_realist_config()
        assert len(config.concession_triggers) >= 2

    def test_config_serialization(self) -> None:
        config = get_scalability_realist_config()
        data = config.model_dump()
        assert data["persona_type"] == "scalability_realist"
        assert "system_prompt" in data
        assert len(data["reward_patterns"]) > 0
