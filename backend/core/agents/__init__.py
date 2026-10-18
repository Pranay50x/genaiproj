"""
core/agents/__init__.py

Phase 6 — Debater Persona Engineering

Agent persona definitions for the Multi-Agent Consensus & Argumentation Engine.

Modules:
  - base_persona.py        — Abstract base class and prompt builder utilities
  - cost_optimist.py        — Cost-Optimist agent persona configuration
  - security_paranoid.py    — Security-Paranoid agent persona configuration
  - scalability_realist.py  — Scalability-Realist agent persona configuration

Conventions:
  - Each persona module exports a ``get_persona_config()`` function that
    returns a fully configured ``PersonaConfig`` instance.
  - System prompts are defined as constants in each module.
  - The ``build_agent_prompt()`` utility in ``base_persona.py`` merges
    the system prompt with runtime context (architecture graph, RAG snippets,
    debate history) at execution time (Phase 7).
"""

from .base_persona import (
    PromptBuilder,
    build_agent_prompt,
    get_all_persona_configs,
    get_persona_config_by_role,
)
from .cost_optimist import get_cost_optimist_config
from .scalability_realist import get_scalability_realist_config
from .security_paranoid import get_security_paranoid_config

__all__ = [
    "PromptBuilder",
    "build_agent_prompt",
    "get_all_persona_configs",
    "get_cost_optimist_config",
    "get_persona_config_by_role",
    "get_scalability_realist_config",
    "get_security_paranoid_config",
]
