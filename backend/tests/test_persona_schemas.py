"""
tests/test_persona_schemas.py

Unit tests for the Phase 6 persona schema definitions.
Validates Pydantic model constraints, serialization, and validation rules.
"""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from models.persona_schemas import (
    AnalysisDimension,
    PenaltyPattern,
    PersonaConfig,
    PersonaType,
    RAGQueryHint,
    RewardPattern,
    ScoringWeight,
)


class TestScoringWeight:
    """Tests for the ScoringWeight model."""

    def test_valid_scoring_weight(self) -> None:
        weight = ScoringWeight(
            dimension=AnalysisDimension.COST_EFFICIENCY,
            weight=0.5,
            rationale="Cost efficiency is the primary concern.",
        )
        assert weight.dimension == AnalysisDimension.COST_EFFICIENCY
        assert weight.weight == 0.5
        assert weight.rationale == "Cost efficiency is the primary concern."

    def test_weight_lower_bound(self) -> None:
        weight = ScoringWeight(
            dimension=AnalysisDimension.LATENCY,
            weight=0.0,
            rationale="Latency is not considered at all.",
        )
        assert weight.weight == 0.0

    def test_weight_upper_bound(self) -> None:
        weight = ScoringWeight(
            dimension=AnalysisDimension.AVAILABILITY,
            weight=1.0,
            rationale="Availability is the only concern.",
        )
        assert weight.weight == 1.0

    def test_weight_below_zero_fails(self) -> None:
        with pytest.raises(ValidationError):
            ScoringWeight(
                dimension=AnalysisDimension.COST_EFFICIENCY,
                weight=-0.1,
                rationale="This should fail validation.",
            )

    def test_weight_above_one_fails(self) -> None:
        with pytest.raises(ValidationError):
            ScoringWeight(
                dimension=AnalysisDimension.COST_EFFICIENCY,
                weight=1.1,
                rationale="This should fail validation.",
            )

    def test_rationale_too_short_fails(self) -> None:
        with pytest.raises(ValidationError):
            ScoringWeight(
                dimension=AnalysisDimension.COST_EFFICIENCY,
                weight=0.5,
                rationale="Hi",
            )

    def test_frozen_immutability(self) -> None:
        weight = ScoringWeight(
            dimension=AnalysisDimension.COST_EFFICIENCY,
            weight=0.5,
            rationale="Cost efficiency is important.",
        )
        with pytest.raises(ValidationError):
            weight.weight = 0.9  # type: ignore[misc]


class TestPenaltyPattern:
    """Tests for the PenaltyPattern model."""

    def test_valid_penalty_pattern(self) -> None:
        pattern = PenaltyPattern(
            pattern_name="idle-compute",
            description="Always-on instances running below 30% utilization.",
            severity="critical",
        )
        assert pattern.pattern_name == "idle-compute"
        assert pattern.severity == "critical"

    def test_pattern_name_too_short_fails(self) -> None:
        with pytest.raises(ValidationError):
            PenaltyPattern(
                pattern_name="ab",
                description="Some valid description here.",
                severity="warning",
            )


class TestRewardPattern:
    """Tests for the RewardPattern model."""

    def test_valid_reward_pattern(self) -> None:
        pattern = RewardPattern(
            pattern_name="serverless-first",
            description="Using serverless compute for event-driven workloads.",
        )
        assert pattern.pattern_name == "serverless-first"

    def test_description_too_short_fails(self) -> None:
        with pytest.raises(ValidationError):
            RewardPattern(
                pattern_name="valid-name",
                description="Short",
            )


class TestRAGQueryHint:
    """Tests for the RAGQueryHint model."""

    def test_valid_rag_hint(self) -> None:
        hint = RAGQueryHint(
            topic="cost optimization",
            query_template="AWS cost optimization best practices for {component}",
        )
        assert hint.topic == "cost optimization"
        assert "{component}" in hint.query_template


class TestPersonaConfig:
    """Tests for the PersonaConfig model."""

    def _make_minimal_config(self, **kwargs: object) -> PersonaConfig:
        """Create a minimal valid PersonaConfig with overridable fields."""
        defaults: dict[str, object] = {
            "persona_type": PersonaType.COST_OPTIMIST,
            "display_name": "Test Agent",
            "tagline": "A test agent for unit testing purposes.",
            "system_prompt": (
                "You are a test agent. Analyze architectures from a testing perspective. "
                "This prompt must be long enough to pass validation."
            ),
            "analysis_priorities": ["Priority one", "Priority two"],
            "scoring_rubric": [
                ScoringWeight(
                    dimension=AnalysisDimension.COST_EFFICIENCY,
                    weight=1.0,
                    rationale="Only dimension for testing.",
                )
            ],
        }
        defaults.update(kwargs)
        return PersonaConfig(**defaults)  # type: ignore[arg-type]

    def test_valid_minimal_config(self) -> None:
        config = self._make_minimal_config()
        assert config.persona_type == PersonaType.COST_OPTIMIST
        assert config.display_name == "Test Agent"
        assert len(config.analysis_priorities) == 2
        assert len(config.scoring_rubric) == 1
        assert config.penalty_patterns == []
        assert config.reward_patterns == []
        assert config.rag_query_hints == []
        assert config.critique_focus_areas == []
        assert config.concession_triggers == []

    def test_config_with_all_fields(self) -> None:
        config = self._make_minimal_config(
            penalty_patterns=[
                PenaltyPattern(
                    pattern_name="test-penalty",
                    description="A test penalty pattern for validation.",
                    severity="warning",
                ),
            ],
            reward_patterns=[
                RewardPattern(
                    pattern_name="test-reward",
                    description="A test reward pattern for validation.",
                ),
            ],
            rag_query_hints=[
                RAGQueryHint(
                    topic="testing",
                    query_template="Test query for {component}",
                ),
            ],
            critique_focus_areas=["Test focus area"],
            concession_triggers=["Test concession trigger"],
        )
        assert len(config.penalty_patterns) == 1
        assert len(config.reward_patterns) == 1
        assert len(config.rag_query_hints) == 1
        assert len(config.critique_focus_areas) == 1
        assert len(config.concession_triggers) == 1

    def test_empty_analysis_priorities_fails(self) -> None:
        with pytest.raises(ValidationError):
            self._make_minimal_config(analysis_priorities=[])

    def test_empty_scoring_rubric_fails(self) -> None:
        with pytest.raises(ValidationError):
            self._make_minimal_config(scoring_rubric=[])

    def test_system_prompt_too_short_fails(self) -> None:
        with pytest.raises(ValidationError):
            self._make_minimal_config(system_prompt="Too short.")

    def test_persona_type_enum_values(self) -> None:
        assert PersonaType.COST_OPTIMIST == "cost_optimist"
        assert PersonaType.SECURITY_PARANOID == "security_paranoid"
        assert PersonaType.SCALABILITY_REALIST == "scalability_realist"

    def test_analysis_dimension_enum_values(self) -> None:
        expected_dimensions = {
            "cost_efficiency",
            "resource_utilization",
            "operational_overhead",
            "data_protection",
            "access_control",
            "network_security",
            "compliance",
            "threat_surface",
            "horizontal_scalability",
            "vertical_scalability",
            "availability",
            "throughput",
            "latency",
            "cache_efficiency",
        }
        actual_dimensions = {dim.value for dim in AnalysisDimension}
        assert actual_dimensions == expected_dimensions

    def test_serialization_roundtrip(self) -> None:
        config = self._make_minimal_config()
        json_str = config.model_dump_json()
        restored = PersonaConfig.model_validate_json(json_str)
        assert restored.persona_type == config.persona_type
        assert restored.display_name == config.display_name
        assert restored.system_prompt == config.system_prompt

    def test_extra_fields_forbidden(self) -> None:
        with pytest.raises(ValidationError):
            self._make_minimal_config(unknown_field="should fail")
