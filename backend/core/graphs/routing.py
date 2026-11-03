"""
core/graphs/routing.py

Phase 8 — Adversarial Edge Routing & Validation

Implements LangGraph conditional edge routing, output validation with
retry loops, and cycle caps for the multi-agent debate state machine.

Key components:
  - ``OutputValidator``            — Schema and circular-logic validation.
  - ``validation_node``            — LangGraph node intercepting agent outputs.
  - ``should_continue_debate``     — Conditional edge deciding continue vs end.
  - ``increment_round_node``       — Round counter incrementer.
  - ``RoutedDebateGraphBuilder``   — Builder for routed topology with cycles.
  - ``create_routed_debate_graph`` — Compiled graph factory.
  - ``run_routed_debate``          — Sync multi-round runner.
  - ``run_routed_debate_async``    — Async multi-round runner.
"""

from __future__ import annotations

import logging
import re
from typing import Any, cast

from langgraph.graph import END, START, StateGraph
from pydantic import ValidationError

from core.agents.gemini_client import GeminiJudgeClient
from core.agents.groq_client import (
    GroqDebaterClient,
    generate_mock_debater_output,
)
from core.agents.judge_node import (
    create_async_judge_node,
    create_judge_node,
)
from core.agents.nodes import (
    create_async_debater_node,
    create_debater_node,
    format_debater_output_to_content,
)
from core.graphs.context_injection import ContextInjector, rag_context_node
from core.graphs.debate_graph import (
    ALL_DEBATER_NODES,
    NODE_CONTEXT_INJECTION,
    NODE_COST_OPTIMIST,
    NODE_SCALABILITY_REALIST,
    NODE_SECURITY_PARANOID,
)
from models.agent_output import AgentRole, DebaterOutput
from models.graph_state import DebateMessage, DebateState, ValidationResult

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Node Name Constants (Phase 8 & 9 additions)
# ---------------------------------------------------------------------------

NODE_VALIDATION = "validation"
NODE_INCREMENT_ROUND = "increment_round"
NODE_JUDGE = "judge"

# ---------------------------------------------------------------------------
# Routing Edge Labels
# ---------------------------------------------------------------------------

ROUTE_CONTINUE = "continue"
ROUTE_END = "end"

# ---------------------------------------------------------------------------
# Defaults
# ---------------------------------------------------------------------------

DEFAULT_MAX_ROUNDS = 3
DEFAULT_MAX_RETRIES = 2
CIRCULAR_LOGIC_THRESHOLD = 0.75


# ---------------------------------------------------------------------------
# Internal Helpers
# ---------------------------------------------------------------------------


_CIRCULAR_STOP_WORDS = {
    "a",
    "about",
    "above",
    "after",
    "again",
    "against",
    "all",
    "am",
    "an",
    "and",
    "any",
    "are",
    "as",
    "at",
    "be",
    "because",
    "been",
    "before",
    "being",
    "below",
    "between",
    "both",
    "but",
    "by",
    "could",
    "did",
    "do",
    "does",
    "doing",
    "down",
    "during",
    "each",
    "few",
    "for",
    "from",
    "further",
    "had",
    "has",
    "have",
    "having",
    "he",
    "her",
    "here",
    "hers",
    "herself",
    "him",
    "himself",
    "his",
    "how",
    "i",
    "if",
    "in",
    "into",
    "is",
    "it",
    "its",
    "itself",
    "me",
    "more",
    "most",
    "my",
    "myself",
    "no",
    "nor",
    "not",
    "of",
    "off",
    "on",
    "once",
    "only",
    "or",
    "other",
    "our",
    "ours",
    "ourselves",
    "out",
    "over",
    "own",
    "same",
    "she",
    "should",
    "so",
    "some",
    "such",
    "than",
    "that",
    "the",
    "their",
    "theirs",
    "them",
    "themselves",
    "then",
    "there",
    "these",
    "they",
    "this",
    "those",
    "through",
    "to",
    "too",
    "under",
    "until",
    "up",
    "very",
    "was",
    "we",
    "were",
    "what",
    "when",
    "where",
    "which",
    "while",
    "who",
    "whom",
    "why",
    "with",
    "would",
    "you",
    "your",
    "yours",
    "yourself",
    "yourselves",
}

_MARKDOWN_BOILERPLATE = {
    "proposed",
    "architecture",
    "stance",
    "primary",
    "trade-off",
    "core",
    "arguments",
    "evidence",
    "critique",
    "opponents",
    "concessions",
    "affected",
    "round",
    "high",
    "medium",
    "low",
    "against",
    "re",
}


def extract_substantive_tokens(text: str) -> set[str]:
    """Extract substantive words from debate content, filtering template headers and stopwords."""
    tokens = re.findall(r"\b[a-z0-9_\-]{2,}\b", text.lower())
    substantive = {
        w
        for w in tokens
        if w not in _CIRCULAR_STOP_WORDS and w not in _MARKDOWN_BOILERPLATE and not w.isdigit()
    }
    return substantive if substantive else set(tokens)


def compute_substantive_overlap(text_a: str, text_b: str) -> float:
    """Compute Jaccard similarity focusing on substantive argument tokens."""
    tokens_a = extract_substantive_tokens(text_a)
    tokens_b = extract_substantive_tokens(text_b)
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a & tokens_b
    union = tokens_a | tokens_b
    return len(intersection) / len(union) if union else 0.0


def compute_word_overlap(text_a: str, text_b: str) -> float:
    """Compute Jaccard similarity between the word sets of two texts.

    Args:
        text_a: First text string.
        text_b: Second text string.

    Returns:
        Jaccard index in [0.0, 1.0].
    """
    words_a = set(text_a.lower().split())
    words_b = set(text_b.lower().split())
    if not words_a or not words_b:
        return 0.0
    intersection = words_a & words_b
    union = words_a | words_b
    return len(intersection) / len(union) if union else 0.0


def _entry_str(
    entry: dict[str, object],
    key: str,
    default: str = "",
) -> str:
    """Safely extract a string value from a transcript entry dict."""
    val = entry.get(key)
    return str(val) if val is not None else default


def _entry_int(
    entry: dict[str, object],
    key: str,
    default: int = 0,
) -> int:
    """Safely extract an integer value from a transcript entry dict."""
    val = entry.get(key)
    return int(val) if isinstance(val, int) else default


def _generate_replacement_message(
    agent_id: str,
    round_number: int,
    retry_count: int,
) -> dict[str, object]:
    """Generate a valid replacement transcript entry via mock output.

    Args:
        agent_id: Role identifier of the agent whose output failed.
        round_number: Current debate round.
        retry_count: How many retries have occurred (including this one).

    Returns:
        Serialised ``DebateMessage`` dict ready for state injection.
    """
    mock_output = generate_mock_debater_output(
        agent_role=agent_id,
        round_number=round_number,
        retry_count=retry_count,
    )
    content = format_debater_output_to_content(mock_output)
    raw_json_dict: dict[str, object] = dict(mock_output.model_dump())

    message = DebateMessage(
        agent_id=agent_id,
        round_number=round_number,
        content=content,
        raw_json=raw_json_dict,
        is_valid=True,
        retry_count=retry_count,
    )
    result: dict[str, object] = dict(message.model_dump())
    return result


# ---------------------------------------------------------------------------
# Output Validator
# ---------------------------------------------------------------------------


class OutputValidator:
    """Validates debater outputs for schema conformance and logic quality.

    Performs two checks on each transcript entry:

    1. **Schema validation** — ensures ``raw_json`` conforms to
       ``DebaterOutput``.
    2. **Circular logic detection** — flags outputs that substantially
       repeat arguments from prior rounds (Jaccard word overlap ≥
       threshold).
    """

    def __init__(
        self,
        max_retries: int = DEFAULT_MAX_RETRIES,
        circular_threshold: float = CIRCULAR_LOGIC_THRESHOLD,
    ) -> None:
        """Initialise the validator.

        Args:
            max_retries: Max replacement retries for invalid entries.
            circular_threshold: Jaccard threshold for circular-logic
                detection.
        """
        self._max_retries = max_retries
        self._circular_threshold = circular_threshold

    @property
    def max_retries(self) -> int:
        """Maximum replacement retries for an invalid entry."""
        return self._max_retries

    @property
    def circular_threshold(self) -> float:
        """Jaccard similarity threshold for circular logic."""
        return self._circular_threshold

    # -- Schema ----------------------------------------------------------

    def validate_schema(
        self,
        agent_id: str,
        raw_json: object,
    ) -> ValidationResult:
        """Validate ``raw_json`` against the ``DebaterOutput`` schema.

        Args:
            agent_id: Identifier of the agent that produced the output.
            raw_json: The ``raw_json`` field from a transcript entry.

        Returns:
            ``ValidationResult`` indicating pass or fail.
        """
        if not isinstance(raw_json, dict):
            return ValidationResult(
                agent_id=agent_id,
                is_valid=False,
                errors=["Missing or non-dict raw_json in transcript entry"],
                retry_requested=True,
            )
        try:
            DebaterOutput.model_validate(raw_json)
            return ValidationResult(
                agent_id=agent_id,
                is_valid=True,
            )
        except ValidationError as err:
            return ValidationResult(
                agent_id=agent_id,
                is_valid=False,
                errors=[f"DebaterOutput schema validation failed ({err.error_count()} error(s))"],
                retry_requested=True,
            )

    # -- Circular Logic --------------------------------------------------

    def detect_circular_logic(
        self,
        current_content: str,
        agent_id: str,
        prior_entries: list[dict[str, object]],
    ) -> bool:
        """Check whether current arguments repeat prior-round content.

        Args:
            current_content: Content string from the current round.
            agent_id: The agent whose content is being checked.
            prior_entries: Transcript entries from earlier rounds.

        Returns:
            ``True`` if word overlap with any same-agent prior
            entry meets or exceeds ``circular_threshold``.
        """
        for entry in prior_entries:
            if _entry_str(entry, "agent_id") != agent_id:
                continue
            prior_content = _entry_str(entry, "content")
            if not prior_content:
                continue
            raw_overlap = compute_word_overlap(current_content, prior_content)
            substantive_overlap = compute_substantive_overlap(current_content, prior_content)
            # Use minimum of raw and substantive overlap to filter out boilerplate inflation
            if min(raw_overlap, substantive_overlap) >= self._circular_threshold:
                return True
        return False

    # -- Full Entry Validation -------------------------------------------

    def validate_entry(
        self,
        entry: dict[str, object],
        prior_entries: list[dict[str, object]],
        current_round: int,
    ) -> ValidationResult:
        """Full validation of a single transcript entry.

        Runs schema validation first, then circular-logic detection
        (only for rounds > 1).

        Args:
            entry: Serialised ``DebateMessage`` dict from transcript.
            prior_entries: Transcript entries from prior rounds.
            current_round: The current debate round number.

        Returns:
            Aggregated ``ValidationResult``.
        """
        agent_id = _entry_str(entry, "agent_id", "unknown")

        # 1. Schema validation
        raw_json_val: object = entry.get("raw_json")
        schema_result = self.validate_schema(agent_id, raw_json_val)
        if not schema_result.is_valid:
            return schema_result

        # 2. Circular logic detection (round > 1 only)
        if current_round > 1:
            content = _entry_str(entry, "content")
            if self.detect_circular_logic(content, agent_id, prior_entries):
                return ValidationResult(
                    agent_id=agent_id,
                    is_valid=False,
                    errors=[
                        "Circular logic detected: argument "
                        "substantially repeats prior round content"
                    ],
                    retry_requested=True,
                )

        return schema_result


# ---------------------------------------------------------------------------
# LangGraph Node Functions
# ---------------------------------------------------------------------------


def validation_node(
    state: DebateState,
    validator: OutputValidator | None = None,
) -> dict[str, object]:
    """LangGraph node validating debater outputs for the current round.

    Intercepts transcript entries, validates each against the
    ``DebaterOutput`` schema, and checks for circular logic.  Invalid
    entries trigger replacement via the deterministic mock generator
    (up to ``max_retries``).

    Args:
        state: Current LangGraph debate state.
        validator: ``OutputValidator`` instance (default created if
            ``None``).

    Returns:
        State update with ``validations`` list and optional
        ``transcript`` replacement entries.
    """
    val = validator or OutputValidator()
    current_round = int(state.get("current_round") or 1)
    transcript: list[dict[str, object]] = list(state.get("transcript") or [])

    # Partition transcript by round
    current_entries: list[dict[str, object]] = []
    prior_entries: list[dict[str, object]] = []
    for entry in transcript:
        round_num = _entry_int(entry, "round_number", 0)
        if round_num == current_round:
            current_entries.append(entry)
        elif round_num < current_round:
            prior_entries.append(entry)

    new_validations: list[dict[str, object]] = []
    replacement_messages: list[dict[str, object]] = []

    for entry in current_entries:
        result = val.validate_entry(entry, prior_entries, current_round)

        if not result.is_valid and result.retry_requested:
            agent_id = _entry_str(entry, "agent_id", "unknown")
            retry_count = _entry_int(entry, "retry_count", 0)

            if retry_count < val.max_retries:
                replacement = _generate_replacement_message(
                    agent_id=agent_id,
                    round_number=current_round,
                    retry_count=retry_count + 1,
                )
                replacement_messages.append(replacement)
                logger.warning(
                    "Validation failed for '%s' round %d (retry %d/%d): %s",
                    agent_id,
                    current_round,
                    retry_count + 1,
                    val.max_retries,
                    "; ".join(result.errors),
                )
                # Mark as recovered via retry
                result = ValidationResult(
                    agent_id=agent_id,
                    is_valid=True,
                    errors=list(result.errors) + [f"Replaced via retry #{retry_count + 1}"],
                    retry_requested=False,
                )
            else:
                logger.error(
                    "Max retries exhausted for '%s' round %d: %s",
                    agent_id,
                    current_round,
                    "; ".join(result.errors),
                )

        new_validations.append(dict(result.model_dump()))

    state_update: dict[str, object] = {
        "validations": new_validations,
    }
    if replacement_messages:
        state_update["transcript"] = replacement_messages
    return state_update


def should_continue_debate(state: DebateState) -> str:
    """Conditional edge function determining debate continuation.

    Terminates when any of these conditions hold:

    1. ``is_complete`` is ``True``.
    2. ``current_round >= max_rounds`` (cycle cap reached).
    3. ``error`` is set (fatal error encountered).

    Args:
        state: Current LangGraph debate state.

    Returns:
        ``"continue"`` to advance to the next round, or ``"end"``
        to terminate the debate.
    """
    if state.get("is_complete", False):
        logger.info("Debate marked complete. Terminating.")
        return ROUTE_END

    if state.get("error"):
        logger.error("Fatal error in state. Terminating debate.")
        return ROUTE_END

    current_round = int(state.get("current_round") or 1)
    max_rounds = int(state.get("max_rounds") or DEFAULT_MAX_ROUNDS)

    if current_round >= max_rounds:
        logger.info(
            "Cycle cap reached: round %d/%d. Terminating debate.",
            current_round,
            max_rounds,
        )
        return ROUTE_END

    logger.info(
        "Continuing debate: round %d/%d complete.",
        current_round,
        max_rounds,
    )
    return ROUTE_CONTINUE


def increment_round_node(state: DebateState) -> dict[str, object]:
    """LangGraph node advancing the round counter.

    Args:
        state: Current LangGraph debate state.

    Returns:
        State update incrementing ``current_round`` by 1.
    """
    current_round = int(state.get("current_round") or 1)
    next_round = current_round + 1
    logger.info(
        "Advancing debate from round %d to round %d.",
        current_round,
        next_round,
    )
    return {"current_round": next_round}


# ---------------------------------------------------------------------------
# Routed Debate Graph Builder
# ---------------------------------------------------------------------------


class RoutedDebateGraphBuilder:
    """Builder for the adversarial debate graph with validation and cycles.

    Supports both parallel fan-out and sequential debater execution,
    with a validation node, conditional continuation edges, and
    cycle-back for multi-round debates.

    Parallel topology::

      START → context_injection → [debaters fan-out]
        → [fan-in] → validation → should_continue?
          ├── "continue" → increment_round → context_injection
          └── "end"      → END

    Sequential topology::

      START → context_injection → cost_optimist → security_paranoid
        → scalability_realist → validation → should_continue?
          ├── "continue" → increment_round → context_injection
          └── "end"      → END
    """

    def __init__(
        self,
        llm_client: GroqDebaterClient | None = None,
        injector: ContextInjector | None = None,
        validator: OutputValidator | None = None,
        judge_client: GeminiJudgeClient | None = None,
        include_judge: bool = False,
        is_async: bool = False,
    ) -> None:
        """Initialise the routed graph builder.

        Args:
            llm_client: Groq LLM client for debater text generation.
            injector: RAG context injector for ChromaDB retrieval.
            validator: Output validator instance.
            judge_client: Gemini client for Judge synthesis.
            include_judge: Whether to append the Judge synthesis node at termination.
            is_async: Whether to use async node handlers.
        """
        self._client = llm_client or GroqDebaterClient()
        self._injector = injector or ContextInjector()
        self._validator = validator or OutputValidator()
        self._include_judge = include_judge or (judge_client is not None)
        self._judge_client = judge_client or (GeminiJudgeClient() if self._include_judge else None)
        self._is_async = is_async
        self._builder: Any = StateGraph(DebateState)

    @property
    def builder(self) -> object:
        """The underlying LangGraph ``StateGraph`` instance."""
        return self._builder

    def register_nodes(self) -> RoutedDebateGraphBuilder:
        """Register all graph nodes.

        Registers context injection, debater agents, validation,
        round increment, and optional Judge synthesis nodes.

        Returns:
            Self for fluent chaining.
        """
        injector = self._injector
        client = self._client
        validator = self._validator
        judge_client = self._judge_client

        # 1. RAG Context Injection
        def context_node(state: DebateState) -> dict[str, object]:
            return rag_context_node(state, injector=injector)

        self._builder.add_node(NODE_CONTEXT_INJECTION, context_node)

        # 2. Debater Agent Nodes
        if self._is_async:
            self._builder.add_node(
                NODE_COST_OPTIMIST,
                create_async_debater_node(AgentRole.COST_OPTIMIST, client),
            )
            self._builder.add_node(
                NODE_SECURITY_PARANOID,
                create_async_debater_node(AgentRole.SECURITY_PARANOID, client),
            )
            self._builder.add_node(
                NODE_SCALABILITY_REALIST,
                create_async_debater_node(AgentRole.SCALABILITY_REALIST, client),
            )
        else:
            self._builder.add_node(
                NODE_COST_OPTIMIST,
                create_debater_node(AgentRole.COST_OPTIMIST, client),
            )
            self._builder.add_node(
                NODE_SECURITY_PARANOID,
                create_debater_node(AgentRole.SECURITY_PARANOID, client),
            )
            self._builder.add_node(
                NODE_SCALABILITY_REALIST,
                create_debater_node(AgentRole.SCALABILITY_REALIST, client),
            )

        # 3. Validation Node
        def validate_node(
            state: DebateState,
        ) -> dict[str, object]:
            return validation_node(state, validator=validator)

        self._builder.add_node(NODE_VALIDATION, validate_node)

        # 4. Round Increment Node
        self._builder.add_node(NODE_INCREMENT_ROUND, increment_round_node)

        # 5. Judge Synthesis Node (Phase 9)
        if self._include_judge:
            if self._is_async:
                self._builder.add_node(
                    NODE_JUDGE,
                    create_async_judge_node(judge_client),
                )
            else:
                self._builder.add_node(
                    NODE_JUDGE,
                    create_judge_node(judge_client),
                )

        return self

    def wire_routed_topology(self, mode: str = "parallel") -> RoutedDebateGraphBuilder:
        """Wire the routed topology with validation and cycle-back.

        Args:
            mode: ``"parallel"`` (default) for fan-out/fan-in, or
                ``"sequential"`` for pipeline execution.

        Returns:
            Self for fluent chaining.
        """
        # START → context_injection
        self._builder.add_edge(START, NODE_CONTEXT_INJECTION)

        if mode == "sequential":
            # Sequential pipeline
            self._builder.add_edge(NODE_CONTEXT_INJECTION, NODE_COST_OPTIMIST)
            self._builder.add_edge(NODE_COST_OPTIMIST, NODE_SECURITY_PARANOID)
            self._builder.add_edge(NODE_SECURITY_PARANOID, NODE_SCALABILITY_REALIST)
            self._builder.add_edge(NODE_SCALABILITY_REALIST, NODE_VALIDATION)
        else:
            # Parallel fan-out / fan-in
            for node_name in ALL_DEBATER_NODES:
                self._builder.add_edge(NODE_CONTEXT_INJECTION, node_name)
                self._builder.add_edge(node_name, NODE_VALIDATION)

        # Conditional edge: validation → continue or end
        end_target = NODE_JUDGE if self._include_judge else END
        self._builder.add_conditional_edges(
            NODE_VALIDATION,
            should_continue_debate,
            {
                ROUTE_CONTINUE: NODE_INCREMENT_ROUND,
                ROUTE_END: end_target,
            },
        )

        # If Judge is included, Judge transitions to END
        if self._include_judge:
            self._builder.add_edge(NODE_JUDGE, END)

        # Cycle-back: increment_round → context_injection
        self._builder.add_edge(NODE_INCREMENT_ROUND, NODE_CONTEXT_INJECTION)

        return self

    def compile(self) -> object:
        """Compile the ``StateGraph`` into a LangGraph runtime.

        Returns:
            Compiled ``StateGraph`` runtime with cycle support.
        """
        return self._builder.compile()


# ---------------------------------------------------------------------------
# Factory & Runner Functions
# ---------------------------------------------------------------------------


def create_routed_debate_graph(
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
    include_judge: bool = False,
    is_async: bool = False,
) -> object:
    """Factory to construct and compile the routed debate graph.

    Args:
        mode: ``"parallel"`` or ``"sequential"`` debater execution.
        llm_client: Optional Groq LLM client.
        injector: Optional RAG context injector.
        validator: Optional output validator.
        judge_client: Optional Gemini client for Judge synthesis.
        include_judge: Whether to append Judge synthesis node.
        is_async: Whether to use async node handlers.

    Returns:
        Compiled ``StateGraph`` runtime ready for invocation.
    """
    builder = RoutedDebateGraphBuilder(
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=include_judge,
        is_async=is_async,
    )
    builder.register_nodes()
    builder.wire_routed_topology(mode=mode)
    return builder.compile()


def run_routed_debate(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
    include_judge: bool = False,
) -> DebateState:
    """Synchronously execute a full multi-round routed debate.

    The graph loops through context injection → debaters → validation
    until the cycle cap (``max_rounds``) is reached or the debate is
    marked complete, optionally culminating in Judge synthesis.

    Args:
        initial_state: Initialised ``DebateState`` dict.
        mode: ``"parallel"`` or ``"sequential"``.
        llm_client: Optional Groq client (defaults to mock mode).
        injector: Optional context injector.
        validator: Optional output validator.
        judge_client: Optional Gemini client for Judge synthesis.
        include_judge: Whether to run the Judge synthesis node at termination.

    Returns:
        Final ``DebateState`` after all rounds and optional synthesis complete.
    """
    graph: Any = create_routed_debate_graph(
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=include_judge,
        is_async=False,
    )
    max_rounds = int(initial_state.get("max_rounds") or DEFAULT_MAX_ROUNDS)
    recursion_limit = max_rounds * 10 + 20
    raw_result: Any = graph.invoke(initial_state, {"recursion_limit": recursion_limit})
    return cast(DebateState, raw_result)


async def run_routed_debate_async(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
    include_judge: bool = False,
) -> DebateState:
    """Asynchronously execute a full multi-round routed debate.

    Args:
        initial_state: Initialised ``DebateState`` dict.
        mode: ``"parallel"`` or ``"sequential"``.
        llm_client: Optional Groq client.
        injector: Optional context injector.
        validator: Optional output validator.
        judge_client: Optional Gemini client for Judge synthesis.
        include_judge: Whether to run the Judge synthesis node at termination.

    Returns:
        Final ``DebateState`` after all rounds and optional synthesis complete.
    """
    graph: Any = create_routed_debate_graph(
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=include_judge,
        is_async=True,
    )
    max_rounds = int(initial_state.get("max_rounds") or DEFAULT_MAX_ROUNDS)
    recursion_limit = max_rounds * 10 + 20
    raw_result: Any = await graph.ainvoke(initial_state, {"recursion_limit": recursion_limit})
    return cast(DebateState, raw_result)


def create_synthesized_debate_graph(
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
    is_async: bool = False,
) -> object:
    """Convenience factory to compile a debate graph concluding with Judge synthesis."""
    return create_routed_debate_graph(
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=True,
        is_async=is_async,
    )


def run_synthesized_debate(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
) -> DebateState:
    """Synchronously execute a full multi-round debate followed by Judge synthesis."""
    return run_routed_debate(
        initial_state=initial_state,
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=True,
    )


async def run_synthesized_debate_async(
    initial_state: DebateState,
    mode: str = "parallel",
    llm_client: GroqDebaterClient | None = None,
    injector: ContextInjector | None = None,
    validator: OutputValidator | None = None,
    judge_client: GeminiJudgeClient | None = None,
) -> DebateState:
    """Asynchronously execute a full multi-round debate followed by Judge synthesis."""
    return await run_routed_debate_async(
        initial_state=initial_state,
        mode=mode,
        llm_client=llm_client,
        injector=injector,
        validator=validator,
        judge_client=judge_client,
        include_judge=True,
    )
