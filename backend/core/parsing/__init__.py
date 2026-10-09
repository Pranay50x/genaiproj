"""
core/parsing/__init__.py

Phase 5 — Declarative Diagram Parsing (Mermaid.js)

Provides utilities for parsing Mermaid.js diagrams into an AST,
and compiling that AST into a standard ArchitectureGraph.
"""

from .graph_compiler import GraphCompiler
from .mermaid_parser import MermaidParser, MermaidParserError

__all__ = [
    "MermaidParser",
    "MermaidParserError",
    "GraphCompiler",
]
