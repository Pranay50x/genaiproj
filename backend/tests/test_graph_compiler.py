"""
tests/test_graph_compiler.py
"""

import pytest

from core.parsing.graph_compiler import GraphCompiler
from models.mermaid_schemas import (
    MermaidAST,
    MermaidDirection,
    MermaidEdge,
    MermaidEdgeType,
    MermaidNode,
    MermaidNodeShape,
    MermaidSubgraph,
)


@pytest.fixture
def compiler() -> GraphCompiler:
    return GraphCompiler()


def test_compile_infers_types(compiler: GraphCompiler) -> None:
    ast = MermaidAST(
        diagram_type="graph",
        direction=MermaidDirection.TD,
        nodes=[
            MermaidNode(id="A", label="API Gateway", shape=MermaidNodeShape.RECTANGLE),
            MermaidNode(id="B", label="Users DB", shape=MermaidNodeShape.CYLINDER),
            MermaidNode(id="C", label="Kafka", shape=MermaidNodeShape.ROUNDED),
            MermaidNode(id="D", label="UnknownThing", shape=MermaidNodeShape.DEFAULT),
        ],
        edges=[
            MermaidEdge(source="A", target="B", edge_type=MermaidEdgeType.ARROW),
            MermaidEdge(source="A", target="C", edge_type=MermaidEdgeType.ARROW),
        ],
        subgraphs=[
            MermaidSubgraph(id="sub1", title="Database Tier", node_ids=["D"])
        ],
    )

    graph = compiler.compile(ast)

    assert len(graph.nodes) == 4
    assert len(graph.edges) == 2

    # A (API Gateway) -> load-balancer or service? "gateway" -> load-balancer
    node_a = next(n for n in graph.nodes if n.id == "A")
    assert node_a.node_type == "load-balancer"
    assert node_a.metadata["shape"] == "rectangle"

    # B (Cylinder) -> database
    node_b = next(n for n in graph.nodes if n.id == "B")
    assert node_b.node_type == "database"

    # C (Kafka) -> queue
    node_c = next(n for n in graph.nodes if n.id == "C")
    assert node_c.node_type == "queue"

    # D (UnknownThing in "Database Tier") -> database
    node_d = next(n for n in graph.nodes if n.id == "D")
    assert node_d.node_type == "database"
