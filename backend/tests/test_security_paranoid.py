"""
tests/test_security_paranoid.py

Unit tests for the Security-Paranoid agent persona (Phase 6).
Validates the persona config, system prompt content, scoring rubric,
penalty/reward patterns, and RAG query hints.
"""

from __future__ import annotations

from core.agents.security_paranoid import (
    SECURITY_PARANOID_SYSTEM_PROMPT,
    get_security_paranoid_config,
)
from models.persona_schemas import AnalysisDimension, PersonaType


class TestSecurityParanoidConfig:
    """Tests for the Security-Paranoid persona configuration."""

    def test_persona_type(self) -> None:
        config = get_security_paranoid_config()
        assert config.persona_type == PersonaType.SECURITY_PARANOID

    def test_display_name(self) -> None:
        config = get_security_paranoid_config()
        assert config.display_name == "Security-Paranoid Agent"

    def test_tagline_not_empty(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.tagline) > 10

    def test_system_prompt_length(self) -> None:
        assert len(SECURITY_PARANOID_SYSTEM_PROMPT) > 500

    def test_system_prompt_contains_identity(self) -> None:
        assert "Security-Paranoid Agent" in SECURITY_PARANOID_SYSTEM_PROMPT

    def test_system_prompt_enforces_zero_trust(self) -> None:
        prompt_lower = SECURITY_PARANOID_SYSTEM_PROMPT.lower()
        assert "zero-trust" in prompt_lower or "zero trust" in prompt_lower

    def test_system_prompt_mandates_encryption(self) -> None:
        assert "encryption" in SECURITY_PARANOID_SYSTEM_PROMPT.lower()
        assert "TLS 1.3" in SECURITY_PARANOID_SYSTEM_PROMPT
        assert "AES-256" in SECURITY_PARANOID_SYSTEM_PROMPT

    def test_system_prompt_enforces_least_privilege(self) -> None:
        assert "least-privilege" in SECURITY_PARANOID_SYSTEM_PROMPT.lower()

    def test_system_prompt_requires_audit_logging(self) -> None:
        assert "audit" in SECURITY_PARANOID_SYSTEM_PROMPT.lower()

    def test_system_prompt_mentions_opponents(self) -> None:
        assert "Cost-Optimist Agent" in SECURITY_PARANOID_SYSTEM_PROMPT
        assert "Scalability-Realist Agent" in SECURITY_PARANOID_SYSTEM_PROMPT

    def test_system_prompt_references_standards(self) -> None:
        prompt = SECURITY_PARANOID_SYSTEM_PROMPT
        assert "NIST" in prompt
        assert "OWASP" in prompt

    def test_system_prompt_mentions_breach_costs(self) -> None:
        assert "breach" in SECURITY_PARANOID_SYSTEM_PROMPT.lower()

    def test_analysis_priorities_not_empty(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.analysis_priorities) >= 5

    def test_analysis_priorities_start_with_zero_trust(self) -> None:
        config = get_security_paranoid_config()
        first_priority = config.analysis_priorities[0].lower()
        assert "zero-trust" in first_priority or "authenticate" in first_priority

    def test_scoring_rubric_weights_sum(self) -> None:
        config = get_security_paranoid_config()
        total = sum(w.weight for w in config.scoring_rubric)
        assert abs(total - 1.0) < 0.01, f"Weights sum to {total}, expected ~1.0"

    def test_data_protection_is_highest_weight(self) -> None:
        config = get_security_paranoid_config()
        dp_weight = next(
            w for w in config.scoring_rubric if w.dimension == AnalysisDimension.DATA_PROTECTION
        )
        for other in config.scoring_rubric:
            if other.dimension != AnalysisDimension.DATA_PROTECTION:
                assert dp_weight.weight >= other.weight

    def test_has_penalty_patterns(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.penalty_patterns) >= 4

    def test_penalty_patterns_have_implicit_trust(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "implicit-trust-between-services" in pattern_names

    def test_penalty_patterns_have_plaintext_data(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "plaintext-data-at-rest" in pattern_names

    def test_penalty_patterns_have_overly_permissive_iam(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "overly-permissive-iam" in pattern_names

    def test_penalty_patterns_have_hardcoded_secrets(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.penalty_patterns}
        assert "hardcoded-secrets" in pattern_names

    def test_has_reward_patterns(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.reward_patterns) >= 3

    def test_reward_patterns_have_zero_trust(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "zero-trust-network" in pattern_names

    def test_reward_patterns_have_defense_in_depth(self) -> None:
        config = get_security_paranoid_config()
        pattern_names = {p.pattern_name for p in config.reward_patterns}
        assert "defense-in-depth" in pattern_names

    def test_has_rag_query_hints(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.rag_query_hints) >= 3

    def test_rag_hints_cover_core_topics(self) -> None:
        config = get_security_paranoid_config()
        topics = {hint.topic for hint in config.rag_query_hints}
        assert "zero-trust architecture" in topics
        assert "encryption standards" in topics
        assert "access control" in topics

    def test_has_critique_focus_areas(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.critique_focus_areas) >= 3

    def test_has_concession_triggers(self) -> None:
        config = get_security_paranoid_config()
        assert len(config.concession_triggers) >= 2

    def test_config_serialization(self) -> None:
        config = get_security_paranoid_config()
        data = config.model_dump()
        assert data["persona_type"] == "security_paranoid"
        assert "system_prompt" in data
        assert len(data["penalty_patterns"]) > 0
