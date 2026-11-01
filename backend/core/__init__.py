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

  Phase 7 → graphs/                  — LangGraph State Machine & Context Injection
    - debate_graph.py                — StateGraph builder, compilation, turn execution
    - context_injection.py           — ChromaDB RAG context injector & node

  Phase 7 → agents/                  — Groq API Integration & Debater Nodes
    - groq_client.py                 — Groq API client with Llama 3 & JSON enforcement
    - nodes.py                       — LangGraph node functions for debater personas

  Phase 8 → graphs/                  — Adversarial Edge Routing & Validation
    - routing.py                     — Conditional routing, validation loop, cycle caps

  Phase 9 → agents/                  — The Judge Synthesis Node (Gemini & Pareto Optimality)
    - gemini_client.py               — Google Gemini API client & deterministic mock synthesis
    - judge_persona.py               — Pareto optimization prompting & transcript formatters
    - judge_node.py                  — LangGraph Judge synthesis node (sync & async)

  Phase 10 → routers/               — FastAPI endpoint integration & SSE streaming
    - debate.py                      — POST /debate/run, POST /debate/stream

Conventions:
  - All LangGraph graphs live in core/graphs/
  - All agent persona configs and node functions live in core/agents/
  - Vector DB / RAG utilities live in core/vectordb/
  - Parsing utilities live in core/parsing/
  - Ingestion pipeline lives in core/ingestion/
"""
