"""
models/

Pydantic schemas and TypedDicts for all data structures.

Phase 2 will populate this package with:
  - input_schemas.py   — Pydantic models for system design input (text + Mermaid.js)
  - graph_state.py     — DebateState TypedDict for LangGraph state machine
  - agent_output.py    — Strict JSON schema required from each debating agent

Conventions:
  - All I/O types MUST be defined here — never define schemas inline in routers.
  - Use Pydantic v2 model_config for strict validation.
  - TypedDicts (for LangGraph state) go in graph_state.py only.
"""
