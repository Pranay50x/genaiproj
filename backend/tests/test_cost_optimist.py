"""
tests/test_cost_optimist.py

Unit tests for the Cost-Optimist agent persona (Phase 6).
Validates the persona config, system prompt content, scoring rubric,
penalty/reward patterns, and RAG query hints.
"""

from __future__ import annotations

from core.agents.cost_optimist import COST_OPTIMIST_SYSTEM_PROMPT, get_cost_optimist_config
from models.persona_schemas import AnalysisDimension, PersonaType


class TestCostOptimistConfig:
    """Tests for the Cost-Optimist persona configuration."""

    def test_persona_type(self) -> None:
        config = get_cost_optimist_config()
        assert config.persona_type == PersonaType.COST_OPTIMIST

    def test_display_name(self) -> None:
        config = get_cost_optimist_config()
        assert config.display_name == "Cost-Optimist Agent"

    def test_tagline_not_empty(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.tagline) > 10

    def test_system_prompt_length(self) -> None:
        assert len(COST_OPTIMIST_SYSTEM_PROMPT) > 500

    def test_system_prompt_contains_identity(self) -> None:
        assert "Cost-Optimist Agent" in COST_OPTIMIST_SYSTEM_PROMPT

    def test_system_prompt_contains_prime_directive(self) -> None:
        assert "Minimize infrastructure and operational cost" in COST_OPTIMIST_SYSTEM_PROMPT

    def test_system_prompt_enforces_quantification(self) -> None:
        assert "quantify cost impact" in COST_OPTIMIST_SYSTEM_PROMPT.lower()

    def test_system_prompt_penalizes_over_provisioning(self) -> None:
        assert "over-provisioning" in COST_OPTIMIST_SYSTEM_PROMPT.lower()

    def test_system_prompt_penalizes_idle_compute(self) -> None:
        assert "idle compute" in COST_OPTIMIST_SYSTEM_PROMPT.lower()

    def test_system_prompt_mentions_opponents(self) -> None:
        assert "Security-Paranoid Agent" in COST_OPTIMIST_SYSTEM_PROMPT
        assert "Scalability-Realist Agent" in COST_OPTIMIST_SYSTEM_PROMPT

    def test_system_prompt_requires_json_output(self) -> None:
        assert "affected_components" in COST_OPTIMIST_SYSTEM_PROMPT

    def test_analysis_priorities_not_empty(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.analysis_priorities) >= 5

    def test_analysis_priorities_order(self) -> None:
        config = get_cost_optimist_config()
        # First priority should be about eliminating waste
        first_priority = config.analysis_priorities[0].lower()
        assert "idle" in first_priority or "over-provisioned" in first_priority

    def test_scoring_rubric_weights_sum(self) -> None:
        config = get_cost_optimist_config()
        total = sum(w.weight for w in config.scoring_rubric)
        assert abs(total - 1.0) < 0.01, f"Weights sum to {total}, expected ~1.0"

    def test_cost_efficiency_is_highest_weight(self) -> None:
        config = get_cost_optimist_config()
        cost_weight = next(
            w for w in config.scoring_rubric if w.dimension == AnalysisDimension.COST_EFFICIENCY
        )
        for other in config.scoring_rubric:
            if other.dimension != AnalysisDimension.COST_EFFICIENCY:
                assert cost_weight.weight >= other.weight

    def test_has_penalty_patterns(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.penalty_patterns) >= 3

    def test_penalty_patterns_have_idle_compute(self) -> None:
        config = get_cost_optimist_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "idle-compute" in pattern_names

    def test_penalty_patterns_have_over_provisioned_db(self) -> None:
        config = get_cost_optimist_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "over-provisioned-database" in pattern_names

    def test_has_reward_patterns(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.reward_patterns) >= 3

    def test_reward_patterns_have_serverless(self) -> None:
        config = get_cost_optimist_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "serverless-first" in pattern_names

    def test_has_rag_query_hints(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.rag_query_hints) >= 2

    def test_rag_hints_have_component_placeholder(self) -> None:
        config = get_cost_optimist_config()
        for hint in config.rag_query_hints:
            assert "{component}" in hint.query_template

    def test_has_critique_focus_areas(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.critique_focus_areas) >= 3

    def test_has_concession_triggers(self) -> None:
        config = get_cost_optimist_config()
        assert len(config.concession_triggers) >= 2

    def test_config_serialization(self) -> None:
        config = get_cost_optimist_config()
        data = config.model_dump()
        assert data["persona_type"] == "cost_optimist"
        assert "system_prompt" in data
        assert len(data["scoring_rubric"]) > 0
