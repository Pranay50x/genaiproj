"""
tests/test_verification.py

Unit tests for the MACE Independent Verification & Audit Engine:
  - Weight sum constraint verification
  - Score bounds verification
  - Mathematical Pareto dominance proof & false optimality detection
  - Mitigation coverage checking
  - Transcript validation & agent coverage
"""

from __future__ import annotations

from core.verification import compute_pareto_proofs, verify_debate
from models.agent_output import JudgeOutput, Mitigation, Severity, TradeOffEntry
from models.debate_schemas import DebateTranscriptEntry
from models.verification_schemas import VerificationSeverity


def _sample_tradeoff(
    decision: str,
    cost_impact: str,
    security_impact: str,
    scalability_impact: str,
    pareto: bool,
    severity: Severity = Severity.MEDIUM,
) -> TradeOffEntry:
    return TradeOffEntry(
        decision=decision,
        cost_impact=cost_impact,
        security_impact=security_impact,
        scalability_impact=scalability_impact,
        risk_severity=severity,
        pareto_dominant=pareto,
    )


def test_pareto_dominance_proof_correct() -> None:
    """Test pairwise Pareto dominance proof when claims are mathematically correct."""
    # A = [80, 92, 95]
    # B = [50, 78, 35] (strictly dominated by A across all 3 dimensions)
    # C = [91, 72, 75] (trade-off: higher cost savings, but lower security/scalability)
    matrix = [
        _sample_tradeoff(
            "Decision A",
            cost_impact="+$30/mo",
            security_impact="OWASP WAF protection",
            scalability_impact="10x burst handling",
            pareto=True,
        ),
        _sample_tradeoff(
            "Decision B",
            cost_impact="+$500/mo",
            security_impact="Isolated VPC peering",
            scalability_impact="Database bottleneck starvation",
            pareto=False,
        ),
        _sample_tradeoff(
            "Decision C",
            cost_impact="-$500/mo savings",
            security_impact="Standard peering",
            scalability_impact="Standard connection pool",
            pareto=True,
        ),
    ]

    proofs = compute_pareto_proofs(matrix)

    assert len(proofs) == 3
    # A is Pareto-optimal
    assert proofs[0].actual_pareto is True
    assert proofs[0].mismatch is False
    assert 1 in proofs[0].dominates_indices

    # B is dominated by A
    assert proofs[1].actual_pareto is False
    assert proofs[1].mismatch is False
    assert 0 in proofs[1].dominated_by_indices

    # C is Pareto-optimal (trade-off)
    assert proofs[2].actual_pareto is True
    assert proofs[2].mismatch is False


def test_pareto_dominance_proof_catches_false_claim() -> None:
    """Test that a decision falsely claimed to be Pareto-optimal is flagged."""
    # A = [80, 92, 95]
    # B = [50, 78, 35], but falsely claimed pareto=True
    matrix = [
        _sample_tradeoff(
            "Decision A",
            cost_impact="+$30/mo",
            security_impact="OWASP WAF protection",
            scalability_impact="10x burst handling",
            pareto=True,
        ),
        _sample_tradeoff(
            "Decision B",
            cost_impact="+$500/mo",
            security_impact="Isolated VPC peering",
            scalability_impact="Database bottleneck starvation",
            pareto=True,  # False claim
        ),
    ]

    proofs = compute_pareto_proofs(matrix)

    assert proofs[1].claimed_pareto is True
    assert proofs[1].actual_pareto is False
    assert proofs[1].mismatch is True


def test_verify_debate_full_pass() -> None:
    """Test full verification pass with clean transcript and consistent matrix."""
    matrix = [
        _sample_tradeoff(
            "Use Redis Cluster",
            cost_impact="+$30/mo",
            security_impact="OWASP WAF",
            scalability_impact="10x burst",
            pareto=True,
            severity=Severity.HIGH,
        ),
        _sample_tradeoff(
            "Direct DB Calls",
            cost_impact="-$500/mo savings",
            security_impact="Standard peering",
            scalability_impact="Standard pool",
            pareto=True,
            severity=Severity.LOW,
        ),
    ]
    mitigations = [
        Mitigation(
            decision_ref="Use Redis Cluster",
            action="Enable TLS and periodic snapshots",
            priority=Severity.HIGH,
            owner_suggestion="Infra Team",
        )
    ]
    judge_output = JudgeOutput(
        recommended_architecture="Synthesized Redis + DB Architecture",
        trade_off_matrix=matrix,
        mandatory_mitigations=mitigations,
    )

    transcript = [
        DebateTranscriptEntry(
            agent_id="cost_optimist",
            round_number=1,
            content="Direct DB calls save cost",
            is_valid=True,
        ),
        DebateTranscriptEntry(
            agent_id="security_paranoid",
            round_number=1,
            content="Need encryption at rest and in transit",
            is_valid=True,
        ),
        DebateTranscriptEntry(
            agent_id="scalability_realist",
            round_number=1,
            content="Direct DB will bottleneck at 5k QPS",
            is_valid=True,
        ),
    ]

    response = verify_debate(
        transcript=transcript,
        final_matrix=judge_output,
        weights={"cost": 0.33, "security": 0.33, "scalability": 0.34},
    )

    assert response.overall_verdict == "verified"
    assert response.error_count == 0
    assert response.pass_count > 0


def test_verify_debate_weight_sum_failure() -> None:
    """Test that invalid MODA weights trigger an error."""
    response = verify_debate(
        transcript=[],
        final_matrix=None,
        weights={"cost": 0.8, "security": 0.8, "scalability": 0.8},  # sum = 2.4 != 1.0
    )

    assert response.overall_verdict == "errors"
    weight_check = next(c for c in response.checks if c.id == "weight-sum")
    assert weight_check.severity == VerificationSeverity.ERROR
