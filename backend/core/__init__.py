"""
core/

Business logic, LangGraph state machines, and GraphRAG pipelines.

Future modules (by phase):
  Phase 7 → graphs/debate_graph.py     — LangGraph state machine
  Phase 7 → agents/cost_optimist.py    — Cost-Optimist agent node
  Phase 7 → agents/security_paranoid.py
  Phase 7 → agents/scalability_realist.py
  Phase 9 → agents/judge.py            — Gemini synthesis node
  Phase 4 → rag/retriever.py           — ChromaDB retrieval
  Phase 5 → parsing/mermaid_parser.py  — Mermaid.js → JSON graph

Conventions:
  - All LangGraph graphs live in core/graphs/
  - All agent node functions live in core/agents/
  - RAG utilities live in core/rag/
  - Parsing utilities live in core/parsing/
"""
