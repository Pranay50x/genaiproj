"""
core/

Business logic, LangGraph state machines, and GraphRAG pipelines.

Active modules (by phase):
  Phase 3 → ingestion/               — Knowledge corpus ingestion pipeline
    - corpus_sources.py              — AWS WAF + system design pattern corpus
    - chunker.py                     — Recursive character text splitter
    - embedder.py                    — sentence-transformers embedding pipeline
    - ingest.py                      — Orchestrator (source → chunk → embed)

  Phase 4 → vectordb/                — Vector database deployment (RAG setup)
    - chroma_client.py               — ChromaDB client manager + HNSW config
    - loader.py                      — Data loading (Phase 3 → ChromaDB)
    - retriever.py                   — Semantic search / top-K retrieval

  Phase 5 → parsing/                 — Declarative Diagram Parsing (Mermaid.js)
    - mermaid_parser.py              — Pure-Python AST parser
    - graph_compiler.py              — Compiles AST to ArchitectureGraph

  Phase 6 → agents/                  — Debater Persona Engineering
    - base_persona.py                — PromptBuilder + persona registry
    - cost_optimist.py               — Cost-Optimist agent persona config
    - security_paranoid.py           — Security-Paranoid agent persona config
    - scalability_realist.py         — Scalability-Realist agent persona config

Future modules (by phase):
  Phase 7 → graphs/debate_graph.py   — LangGraph state machine (agent nodes)
  Phase 9 → agents/judge.py          — Gemini synthesis node

Conventions:
  - All LangGraph graphs live in core/graphs/
  - All agent persona configs and node functions live in core/agents/
  - Vector DB / RAG utilities live in core/vectordb/
  - Parsing utilities live in core/parsing/
  - Ingestion pipeline lives in core/ingestion/
"""
