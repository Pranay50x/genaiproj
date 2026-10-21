"""
tests/test_routing.py

Comprehensive tests for Phase 8: Adversarial Edge Routing & Validation.

Covers:
  - OutputValidator (schema validation, non-dict handling, circular logic detection)
  - validation_node (validation execution, retry generation, max retries exhaustion)
  - should_continue_debate (cycle caps, completion flag, error aborts, routing edges)
  - increment_round_node (round counter advancement)
  - RoutedDebateGraphBuilder (parallel and sequential topology assembly, compilation)
  - create_routed_debate_graph (factory function)
  - run_routed_debate (synchronous multi-round execution, cycle cap enforcement)
  - run_routed_debate_async (asynchronous multi-round execution)
"""

from __future__ import annotations

from typing import cast

import pytest

from core.agents.groq_client import (
    GroqConfig,
    GroqDebaterClient,
    generate_mock_debater_output,
)
from core.agents.nodes import format_debater_output_to_content
from core.graphs.debate_graph import create_initial_debate_state
from core.graphs.routing import (
    CIRCULAR_LOGIC_THRESHOLD,
    DEFAULT_MAX_RETRIES,
    DEFAULT_MAX_ROUNDS,
    NODE_INCREMENT_ROUND,
    NODE_VALIDATION,
    ROUTE_CONTINUE,
    ROUTE_END,
    OutputValidator,
    RoutedDebateGraphBuilder,
    compute_word_overlap,
    create_routed_debate_graph,
    increment_round_node,
    run_routed_debate,
    run_routed_debate_async,
    should_continue_debate,
    validation_node,
)
from models.agent_output import DebaterOutput
from models.graph_state import DebateMessage, DebateState, ValidationResult

# ---------------------------------------------------------------------------
# Helpers & Fixtures
# ---------------------------------------------------------------------------


def _make_valid_message_dict(
    agent_id: str = "cost_optimist",
    round_number: int = 1,
    retry_count: int = 0,
) -> dict[str, object]:
    """Helper creating a serialised valid DebateMessage dict."""
    output = generate_mock_debater_output(
        agent_role=agent_id,
        round_number=round_number,
    )
    msg = DebateMessage(
        agent_id=agent_id,
        round_number=round_number,
        content=format_debater_output_to_content(output),
        raw_json=dict(output.model_dump()),
        is_valid=True,
        retry_count=retry_count,
    )
    return dict(msg.model_dump())


def _make_invalid_message_dict(
    agent_id: str = "security_paranoid",
    round_number: int = 1,
    retry_count: int = 0,
) -> dict[str, object]:
    """Helper creating a serialised invalid DebateMessage dict (broken schema)."""
    return {
        "agent_id": agent_id,
        "round_number": round_number,
        "content": "Incomplete output that violates DebaterOutput schema.",
        "raw_json": {"incomplete_field": 123},
        "is_valid": True,
        "retry_count": retry_count,
    }


# ---------------------------------------------------------------------------
# 1. OutputValidator Unit Tests
# ---------------------------------------------------------------------------


def test_validator_properties() -> None:
    """Test default and custom configuration properties of OutputValidator."""
    validator = OutputValidator()
    assert validator.max_retries == DEFAULT_MAX_RETRIES
    assert validator.circular_threshold == CIRCULAR_LOGIC_THRESHOLD

    custom_validator = OutputValidator(max_retries=5, circular_threshold=0.85)
    assert custom_validator.max_retries == 5
    assert custom_validator.circular_threshold == 0.85


def test_validator_valid_schema() -> None:
    """Test that a valid DebaterOutput dictionary passes schema validation."""
    validator = OutputValidator()
    mock_output = generate_mock_debater_output(agent_role="cost_optimist", round_number=1)
    raw_json = dict(mock_output.model_dump())

    result: ValidationResult = validator.validate_schema("cost_optimist", raw_json)
    assert result.is_valid is True
    assert result.agent_id == "cost_optimist"
    assert len(result.errors) == 0
    assert result.retry_requested is False


def test_validator_invalid_schema_missing_fields() -> None:
    """Test that missing required fields fail schema validation and request retry."""
    validator = OutputValidator()
    broken_json: dict[str, object] = {"proposed_architecture": "Single server"}

    result: ValidationResult = validator.validate_schema("security_paranoid", broken_json)
    assert result.is_valid is False
    assert result.agent_id == "security_paranoid"
    assert len(result.errors) > 0
    assert "schema validation failed" in result.errors[0]
    assert result.retry_requested is True


def test_validator_non_dict_raw_json() -> None:
    """Test that non-dict raw_json values fail validation gracefully."""
    validator = OutputValidator()

    for invalid_val in ["plain string", 42, None, [1, 2, 3]]:
        result = validator.validate_schema("scalability_realist", invalid_val)
        assert result.is_valid is False
        assert result.retry_requested is True
        assert "Missing or non-dict" in result.errors[0]


def test_compute_word_overlap_utility() -> None:
    """Test Jaccard word overlap helper with various inputs."""
    assert compute_word_overlap("", "") == 0.0
    assert compute_word_overlap("hello world", "") == 0.0
    assert compute_word_overlap("hello world", "world hello") == 1.0

    # 1 common word out of 3 unique: "b" in {"a", "b"} & {"b", "c"} => 1/3
    overlap = compute_word_overlap("a b", "b c")
    assert pytest.approx(overlap, 0.01) == 0.333


def test_detect_circular_logic_no_repeat() -> None:
    """Test that distinctly phrased content does not trigger circular logic."""
    validator = OutputValidator(circular_threshold=0.75)
    prior_entries: list[dict[str, object]] = [
        {
            "agent_id": "cost_optimist",
            "content": "We should use AWS Lambda serverless functions to minimize idle costs.",
        }
    ]

    current_content = (
        "In round two, I emphasize database storage tiering on Amazon S3 Glacier archive."
    )
    is_circular = validator.detect_circular_logic(
        current_content=current_content,
        agent_id="cost_optimist",
        prior_entries=prior_entries,
    )
    assert is_circular is False


def test_detect_circular_logic_high_overlap() -> None:
    """Test that repeating verbatim arguments from a prior round flags circular logic."""
    validator = OutputValidator(circular_threshold=0.75)
    repeated_text = (
        "We should use AWS Lambda serverless functions to "
        "minimize idle compute and provision costs."
    )
    prior_entries: list[dict[str, object]] = [
        {
            "agent_id": "cost_optimist",
            "content": repeated_text,
        }
    ]

    is_circular = validator.detect_circular_logic(
        current_content=repeated_text,
        agent_id="cost_optimist",
        prior_entries=prior_entries,
    )
    assert is_circular is True


def test_detect_circular_logic_ignores_other_agents() -> None:
    """Test that similarity to a different agent's argument does not trigger circular logic."""
    validator = OutputValidator(circular_threshold=0.50)
    text = "Zero-trust mutual TLS with mTLS and identity authentication."
    prior_entries: list[dict[str, object]] = [
        {
            "agent_id": "security_paranoid",
            "content": text,
        }
    ]

    is_circular = validator.detect_circular_logic(
        current_content=text,
        agent_id="cost_optimist",  # Different agent checking against security_paranoid
        prior_entries=prior_entries,
    )
    assert is_circular is False


def test_validate_entry_round_1_skips_circular() -> None:
    """Test that round 1 only validates schema, never flagging circular logic."""
    validator = OutputValidator()
    entry = _make_valid_message_dict(round_number=1)
    prior_entries: list[dict[str, object]] = [
        {"agent_id": "cost_optimist", "content": str(entry["content"])}
    ]

    # Even with identical prior content, round 1 must not check circular logic
    result = validator.validate_entry(entry, prior_entries, current_round=1)
    assert result.is_valid is True


def test_validate_entry_round_2_flags_circular() -> None:
    """Test that round 2 flags circular logic if prior round content is repeated."""
    validator = OutputValidator()
    content_str = "Identical argument repeated across rounds verbatim."
    mock_output = generate_mock_debater_output(agent_role="cost_optimist", round_number=2)
    entry: dict[str, object] = {
        "agent_id": "cost_optimist",
        "round_number": 2,
        "content": content_str,
        "raw_json": dict(mock_output.model_dump()),
    }
    prior_entries: list[dict[str, object]] = [
        {
            "agent_id": "cost_optimist",
            "round_number": 1,
            "content": content_str,
        }
    ]

    result = validator.validate_entry(entry, prior_entries, current_round=2)
    assert result.is_valid is False
    assert result.retry_requested is True
    assert "Circular logic detected" in result.errors[0]


# ---------------------------------------------------------------------------
# 2. validation_node Unit Tests
# ---------------------------------------------------------------------------


def test_validation_node_all_valid_entries() -> None:
    """Test validation node with all valid entries creates validations and no replacements."""
    msg1 = _make_valid_message_dict("cost_optimist", round_number=1)
    msg2 = _make_valid_message_dict("security_paranoid", round_number=1)
    state: DebateState = {
        "current_round": 1,
        "transcript": [msg1, msg2],
    }

    update = validation_node(state)
    assert "validations" in update
    validations = cast(list[dict[str, object]], update.get("validations") or [])
    assert len(validations) == 2
    for v in validations:
        assert v.get("is_valid") is True
    # No invalid entries, so no replacement messages needed in transcript
    assert "transcript" not in update


def test_validation_node_invalid_entry_triggers_retry() -> None:
    """Test that an invalid entry triggers replacement with a mock message and retry counter."""
    valid_msg = _make_valid_message_dict("cost_optimist", round_number=1)
    invalid_msg = _make_invalid_message_dict("security_paranoid", round_number=1, retry_count=0)
    state: DebateState = {
        "current_round": 1,
        "transcript": [valid_msg, invalid_msg],
    }

    update = validation_node(state)
    assert "validations" in update
    assert "transcript" in update

    replacements = cast(list[dict[str, object]], update.get("transcript") or [])
    assert len(replacements) == 1
    replacement = replacements[0]
    assert replacement.get("agent_id") == "security_paranoid"
    assert replacement.get("retry_count") == 1
    assert replacement.get("is_valid") is True

    # Check replacement message satisfies DebaterOutput schema
    raw_json = replacement.get("raw_json")
    assert isinstance(raw_json, dict)
    DebaterOutput.model_validate(raw_json)


def test_validation_node_exhausted_retries() -> None:
    """Test that an invalid entry with retry_count >= max_retries is not replaced."""
    validator = OutputValidator(max_retries=2)
    exhausted_msg = _make_invalid_message_dict("security_paranoid", round_number=1, retry_count=2)
    state: DebateState = {
        "current_round": 1,
        "transcript": [exhausted_msg],
    }

    update = validation_node(state, validator=validator)
    assert "transcript" not in update  # No replacement because retries exhausted

    validations = cast(list[dict[str, object]], update.get("validations") or [])
    assert len(validations) == 1
    val = validations[0]
    assert val.get("is_valid") is False


def test_validation_node_partitions_rounds() -> None:
    """Test that validation_node only validates entries belonging to current_round."""
    round1_msg = _make_valid_message_dict("cost_optimist", round_number=1)
    round2_msg = _make_valid_message_dict("cost_optimist", round_number=2)
    state: DebateState = {
        "current_round": 2,
        "transcript": [round1_msg, round2_msg],
    }

    update = validation_node(state)
    validations = cast(list[dict[str, object]], update.get("validations") or [])
    # Only the round 2 message should be in the validation update
    assert len(validations) == 1


# ---------------------------------------------------------------------------
# 3. should_continue_debate Conditional Edge Tests
# ---------------------------------------------------------------------------


def test_should_continue_debate_returns_continue() -> None:
    """Test that should_continue_debate returns 'continue' when rounds remain."""
    state: DebateState = {
        "current_round": 1,
        "max_rounds": 3,
        "is_complete": False,
    }
    assert should_continue_debate(state) == ROUTE_CONTINUE


def test_should_continue_debate_cycle_cap_reached() -> None:
    """Test that reaching max_rounds terminates the debate with 'end'."""
    state: DebateState = {
        "current_round": 3,
        "max_rounds": 3,
        "is_complete": False,
    }
    assert should_continue_debate(state) == ROUTE_END


def test_should_continue_debate_cycle_cap_exceeded() -> None:
    """Test that exceeding max_rounds also terminates with 'end'."""
    state: DebateState = {
        "current_round": 4,
        "max_rounds": 3,
        "is_complete": False,
    }
    assert should_continue_debate(state) == ROUTE_END


def test_should_continue_debate_is_complete_flag() -> None:
    """Test that is_complete=True immediately terminates debate regardless of round."""
    state: DebateState = {
        "current_round": 1,
        "max_rounds": 5,
        "is_complete": True,
    }
    assert should_continue_debate(state) == ROUTE_END


def test_should_continue_debate_error_flag() -> None:
    """Test that a non-empty error field immediately terminates debate."""
    state: DebateState = {
        "current_round": 1,
        "max_rounds": 5,
        "is_complete": False,
        "error": "ChromaDB connection timeout",
    }
    assert should_continue_debate(state) == ROUTE_END


def test_should_continue_debate_defaults() -> None:
    """Test default values when current_round and max_rounds are omitted."""
    empty_state: DebateState = {}
    # Defaults to current_round=1, max_rounds=3 -> should continue
    assert should_continue_debate(empty_state) == ROUTE_CONTINUE


# ---------------------------------------------------------------------------
# 4. increment_round_node Unit Tests
# ---------------------------------------------------------------------------


def test_increment_round_node_advances_counter() -> None:
    """Test increment_round_node increments current_round by 1."""
    state: DebateState = {"current_round": 1}
    update = increment_round_node(state)
    assert update == {"current_round": 2}

    state_round_2: DebateState = {"current_round": 2}
    update_2 = increment_round_node(state_round_2)
    assert update_2 == {"current_round": 3}


def test_increment_round_node_defaults() -> None:
    """Test increment_round_node handles missing current_round gracefully."""
    empty_state: DebateState = {}
    update = increment_round_node(empty_state)
    assert update == {"current_round": 2}


# ---------------------------------------------------------------------------
# 5. RoutedDebateGraphBuilder & Factory Tests
# ---------------------------------------------------------------------------


def test_routed_graph_builder_parallel_compilation() -> None:
    """Test building and compiling parallel routed debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    builder = RoutedDebateGraphBuilder(llm_client=mock_client)
    builder.register_nodes()
    builder.wire_routed_topology(mode="parallel")
    graph = builder.compile()
    assert graph is not None


def test_routed_graph_builder_sequential_compilation() -> None:
    """Test building and compiling sequential routed debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    builder = RoutedDebateGraphBuilder(llm_client=mock_client)
    builder.register_nodes()
    builder.wire_routed_topology(mode="sequential")
    graph = builder.compile()
    assert graph is not None


def test_routed_graph_builder_async_compilation() -> None:
    """Test building and compiling async routed debate graph."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    builder = RoutedDebateGraphBuilder(llm_client=mock_client, is_async=True)
    builder.register_nodes()
    builder.wire_routed_topology(mode="parallel")
    graph = builder.compile()
    assert graph is not None


def test_create_routed_debate_graph_factory() -> None:
    """Test create_routed_debate_graph convenience factory."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    graph_parallel = create_routed_debate_graph(mode="parallel", llm_client=mock_client)
    assert graph_parallel is not None

    graph_seq = create_routed_debate_graph(mode="sequential", llm_client=mock_client)
    assert graph_seq is not None


# ---------------------------------------------------------------------------
# 6. Multi-Round End-to-End Execution Tests
# ---------------------------------------------------------------------------


def test_run_routed_debate_multi_round_parallel() -> None:
    """Test full multi-round parallel debate execution.

    Runs a 2-round debate:
      - Round 1: context_injection -> 3 debaters -> validation -> increment_round
      - Round 2: context_injection -> 3 debaters -> validation -> END
    Total transcript entries: 6 (3 per round).
    Total validations: 6.
    Final round: 2.
    """
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Microservice e-commerce system with Kafka and Aurora Postgres",
        input_format="text",
        max_rounds=2,
    )

    final_state = run_routed_debate(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    assert final_state.get("current_round") == 2

    transcript = final_state.get("transcript") or []
    assert len(transcript) == 6

    # Verify message distribution across rounds
    round_1_messages = [m for m in transcript if m.get("round_number") == 1]
    round_2_messages = [m for m in transcript if m.get("round_number") == 2]
    assert len(round_1_messages) == 3
    assert len(round_2_messages) == 3

    # Verify each debater participated in both rounds
    for round_msgs in (round_1_messages, round_2_messages):
        agent_ids = {str(m.get("agent_id")) for m in round_msgs}
        assert "cost_optimist" in agent_ids
        assert "security_paranoid" in agent_ids
        assert "scalability_realist" in agent_ids

    # Verify validations recorded
    validations = final_state.get("validations") or []
    assert len(validations) == 6
    for val in validations:
        assert val.get("is_valid") is True


def test_run_routed_debate_multi_round_sequential() -> None:
    """Test full multi-round sequential debate execution."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Event-driven payments architecture with SQS and DynamoDB",
        input_format="text",
        max_rounds=2,
    )

    final_state = run_routed_debate(
        initial_state=initial_state,
        mode="sequential",
        llm_client=mock_client,
    )

    assert final_state.get("current_round") == 2
    transcript = final_state.get("transcript") or []
    assert len(transcript) == 6

    # Verify sequential order in round 1
    assert transcript[0]["agent_id"] == "cost_optimist"
    assert transcript[1]["agent_id"] == "security_paranoid"
    assert transcript[2]["agent_id"] == "scalability_realist"


def test_run_routed_debate_cycle_cap_enforced() -> None:
    """Test that a 3-round debate terminates strictly at round 3 (cycle cap)."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Global content distribution network with CloudFront and Edge Lambdas",
        input_format="text",
        max_rounds=3,
    )

    final_state = run_routed_debate(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    assert final_state.get("current_round") == 3
    transcript = final_state.get("transcript") or []
    # 3 debaters * 3 rounds = 9 messages
    assert len(transcript) == 9

    validations = final_state.get("validations") or []
    assert len(validations) == 9


def test_run_routed_debate_early_termination_is_complete() -> None:
    """Test that setting is_complete=True stops debate without cycling."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Single microservice with SQLite",
        max_rounds=3,
    )
    initial_state["is_complete"] = True

    final_state = run_routed_debate(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    # Should run round 1 then immediately exit because is_complete is True
    assert final_state.get("current_round") == 1
    transcript = final_state.get("transcript") or []
    assert len(transcript) == 3


@pytest.mark.asyncio
async def test_run_routed_debate_async() -> None:
    """Test asynchronous multi-round debate execution."""
    mock_client = GroqDebaterClient(GroqConfig(mock_mode=True))
    initial_state = create_initial_debate_state(
        description="Kubernetes cluster on EKS with Istio service mesh",
        max_rounds=2,
    )

    final_state = await run_routed_debate_async(
        initial_state=initial_state,
        mode="parallel",
        llm_client=mock_client,
    )

    assert final_state.get("current_round") == 2
    transcript = final_state.get("transcript") or []
    assert len(transcript) == 6
    validations = final_state.get("validations") or []
    assert len(validations) == 6


# ---------------------------------------------------------------------------
# 7. Constants and Export Verification Tests
# ---------------------------------------------------------------------------


def test_routing_constants() -> None:
    """Test that all Phase 8 node, route, and default constants are properly defined."""
    assert NODE_VALIDATION == "validation"
    assert NODE_INCREMENT_ROUND == "increment_round"
    assert ROUTE_CONTINUE == "continue"
    assert ROUTE_END == "end"
    assert DEFAULT_MAX_ROUNDS == 3
    assert DEFAULT_MAX_RETRIES == 2
    assert CIRCULAR_LOGIC_THRESHOLD == 0.75
