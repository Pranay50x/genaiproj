"""
core/agents/__init__.py

Phase 6 & 7 — Debater Persona Engineering & LangGraph Agent Nodes

Agent persona definitions, prompt builders, Groq API client integration,
and LangGraph node functions for the Multi-Agent Consensus & Argumentation Engine.

Modules:
  - base_persona.py        — Persona registry and PromptBuilder utilities
  - cost_optimist.py        — Cost-Optimist agent persona configuration
  - security_paranoid.py    — Security-Paranoid agent persona configuration
  - scalability_realist.py  — Scalability-Realist agent persona configuration
  - groq_client.py          — Groq API (Llama 3) client with JSON enforcement
  - nodes.py                — LangGraph node functions for debater personas
"""

from .base_persona import (
    PromptBuilder,
    build_agent_prompt,
    get_all_persona_configs,
    get_persona_config_by_role,
)
from .cost_optimist import get_cost_optimist_config
from .groq_client import (
    GroqConfig,
    GroqDebaterClient,
    clean_and_parse_json,
    generate_mock_debater_output,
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
]
