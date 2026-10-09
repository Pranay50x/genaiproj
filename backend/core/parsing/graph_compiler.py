"""
core/parsing/graph_compiler.py

Phase 5 — Architecture Graph Compiler

Takes a parsed MermaidAST and compiles it into the generic
ArchitectureGraph representation required by the LangGraph state.
"""

from __future__ import annotations

from models.input_schemas import ArchitectureGraph, GraphEdge, GraphNode
from models.mermaid_schemas import MermaidAST, MermaidNode


class GraphCompiler:
    """Compiles a MermaidAST into an ArchitectureGraph."""

    def compile(self, ast: MermaidAST) -> ArchitectureGraph:
        """
        Convert MermaidAST to ArchitectureGraph.

        Infers node types based on shape or subgraph grouping.
        """
        nodes: list[GraphNode] = []
        edges: list[GraphEdge] = []

        # Maps node ID to its containing subgraph for type inference
        node_to_subgraph: dict[str, str] = {}
        for sub in ast.subgraphs:
            for node_id in sub.node_ids:
                node_to_subgraph[node_id] = sub.title

        for m_node in ast.nodes:
            node_type = self._infer_node_type(m_node, node_to_subgraph.get(m_node.id))
            nodes.append(
                GraphNode(
                    id=m_node.id,
                    label=m_node.label,
                    node_type=node_type,
                    metadata={"shape": m_node.shape.value},
                )
            )

        for m_edge in ast.edges:
            edges.append(
                GraphEdge(
                    source=m_edge.source,
                    target=m_edge.target,
                    label=m_edge.label,
                    edge_type=m_edge.edge_type.value,
                )
            )

        return ArchitectureGraph(nodes=nodes, edges=edges)

    def _infer_node_type(
        self, node: MermaidNode, subgraph_title: str | None
    ) -> str | None:
        """Heuristics to guess node type from label, shape, or subgraph."""
        label_lower = node.label.lower()

        # Database / Storage (Cylinder shape usually means DB)
        if node.shape.value == "cylinder":
            return "database"
        if any(
            db in label_lower
            for db in ["db", "database", "postgres", "mysql", "mongo", "redis"]
        ):
            return "database"

        # Queue / Event Bus
        if any(q in label_lower for q in ["queue", "kafka", "sqs", "rabbitmq", "topic", "stream"]):
            return "queue"

        # Cache
        if any(c in label_lower for c in ["cache", "memcached"]):
            return "cache"

        # Gateway / Load Balancer
        if any(g in label_lower for g in ["gateway", "lb", "load balancer", "proxy", "alb"]):
            return "load-balancer"

        # Service / Compute (Default)
        if any(s in label_lower for s in ["service", "api", "app", "worker", "function", "lambda"]):
            return "service"

        # Subgraph hints
        if subgraph_title:
            sub_lower = subgraph_title.lower()
            if "database" in sub_lower or "storage" in sub_lower:
                return "database"
            if "service" in sub_lower or "compute" in sub_lower:
                return "service"

        return None
