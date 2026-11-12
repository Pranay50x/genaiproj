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
    cost: float,
    sec: float,
    scal: float,
    pareto: bool,
    severity: Severity = Severity.MEDIUM,
) -> TradeOffEntry:
    return TradeOffEntry(
        decision=decision,
        cost_impact=f"${cost}",
        security_impact=f"Score {sec}",
        scalability_impact=f"Score {scal}",
        risk_severity=severity,
        pareto_dominant=pareto,
        cost_score=cost,
        security_score=sec,
        scalability_score=scal,
    )


def test_pareto_dominance_proof_correct() -> None:
    """Test pairwise Pareto dominance proof when claims are mathematically correct."""
    # Decision A dominates Decision B across all dimensions
    # A = [80, 80, 80]
    # B = [50, 50, 50]  (dominated by A)
    # C = [90, 40, 40]  (trade-off, not dominated by A since cost is higher)
    matrix = [
        _sample_tradeoff("Decision A", cost=80.0, sec=80.0, scal=80.0, pareto=True),
        _sample_tradeoff("Decision B", cost=50.0, sec=50.0, scal=50.0, pareto=False),
        _sample_tradeoff("Decision C", cost=90.0, sec=40.0, scal=40.0, pareto=True),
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
    # A = [90, 90, 90]
    # B = [60, 60, 60], but falsely claimed pareto=True
    matrix = [
        _sample_tradeoff("Decision A", cost=90.0, sec=90.0, scal=90.0, pareto=True),
        _sample_tradeoff("Decision B", cost=60.0, sec=60.0, scal=60.0, pareto=True),  # False claim
    ]

    proofs = compute_pareto_proofs(matrix)

    assert proofs[1].claimed_pareto is True
    assert proofs[1].actual_pareto is False
    assert proofs[1].mismatch is True


def test_verify_debate_full_pass() -> None:
    """Test full verification pass with clean transcript and consistent matrix."""
    matrix = [
        _sample_tradeoff(
            "Use Redis Cluster", cost=70.0, sec=85.0, scal=90.0, pareto=True, severity=Severity.HIGH
        ),
        _sample_tradeoff(
            "Direct DB Calls", cost=90.0, sec=60.0, scal=40.0, pareto=True, severity=Severity.LOW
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
