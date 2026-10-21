"""
core/agents/__init__.py

Phase 6, 7 & 9 — Debater Personas, Groq Debaters & Gemini Judge Synthesis

Agent persona definitions, prompt builders, Groq API client integration,
Google Gemini API integration, and LangGraph node functions for the
Multi-Agent Consensus & Argumentation Engine.

Modules:
  - base_persona.py        — Persona registry and PromptBuilder utilities
  - cost_optimist.py        — Cost-Optimist agent persona configuration
  - security_paranoid.py    — Security-Paranoid agent persona configuration
  - scalability_realist.py  — Scalability-Realist agent persona configuration
  - groq_client.py          — Groq API (Llama 3) client with JSON enforcement
  - nodes.py                — LangGraph node functions for debaters and judge
  - gemini_client.py        — Google Gemini API client for Pareto synthesis
  - judge_persona.py        — Pareto optimization prompting & transcript formatters
  - judge_node.py           — LangGraph Judge synthesis node functions
"""

from .base_persona import (
    PromptBuilder,
    build_agent_prompt,
    get_all_persona_configs,
    get_persona_config_by_role,
)
from .cost_optimist import get_cost_optimist_config
from .gemini_client import (
    DEFAULT_GEMINI_MODEL,
    FALLBACK_GEMINI_MODEL,
    GeminiConfig,
    GeminiJudgeClient,
    generate_mock_judge_output,
)
from .groq_client import (
    GroqConfig,
    GroqDebaterClient,
    clean_and_parse_json,
    generate_mock_debater_output,
)
from .judge_node import (
    create_async_judge_node,
    create_judge_node,
    format_judge_output_to_content,
    judge_node,
    judge_node_async,
)
from .judge_persona import (
    JUDGE_SYSTEM_INSTRUCTION,
    JudgePromptBuilder,
    build_judge_prompt,
    format_rag_context_for_judge,
    format_transcript_for_judge,
)
from .nodes import (
    cost_optimist_node,
    cost_optimist_node_async,
    create_async_debater_node,
    create_debater_node,
    format_debater_output_to_content,
    scalability_realist_node,
    scalability_realist_node_async,
    security_paranoid_node,
    security_paranoid_node_async,
)
from .scalability_realist import get_scalability_realist_config
from .security_paranoid import get_security_paranoid_config

__all__ = [
    # Phase 6
    "PromptBuilder",
    "build_agent_prompt",
    "get_all_persona_configs",
    "get_cost_optimist_config",
    "get_persona_config_by_role",
    "get_scalability_realist_config",
    "get_security_paranoid_config",
    # Phase 7 — Groq client
    "GroqConfig",
    "GroqDebaterClient",
    "clean_and_parse_json",
    "generate_mock_debater_output",
    # Phase 7 — Debater nodes
    "cost_optimist_node",
    "cost_optimist_node_async",
    "create_async_debater_node",
    "create_debater_node",
    "format_debater_output_to_content",
    "scalability_realist_node",
    "scalability_realist_node_async",
    "security_paranoid_node",
    "security_paranoid_node_async",
    # Phase 9 — Gemini Judge client & Pareto synthesis
    "DEFAULT_GEMINI_MODEL",
    "FALLBACK_GEMINI_MODEL",
    "GeminiConfig",
    "GeminiJudgeClient",
    "JUDGE_SYSTEM_INSTRUCTION",
    "JudgePromptBuilder",
    "build_judge_prompt",
    "create_async_judge_node",
    "create_judge_node",
    "format_judge_output_to_content",
    "format_rag_context_for_judge",
    "format_transcript_for_judge",
    "generate_mock_judge_output",
    "judge_node",
    "judge_node_async",
]
