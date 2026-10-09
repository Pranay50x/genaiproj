"""
tests/test_mermaid_parser.py
"""

import pytest

from core.parsing.mermaid_parser import MermaidParser, MermaidParserError
from models.mermaid_schemas import MermaidDirection, MermaidEdgeType, MermaidNodeShape


@pytest.fixture
def parser() -> MermaidParser:
    return MermaidParser()


def test_parse_simple_graph(parser: MermaidParser) -> None:
    code = """
    graph TD
        A[Client] --> B(Load Balancer)
        B --> C{API Gateway}
        C -.->|Async| D[(Database)]
    """
    ast = parser.parse(code)

    assert ast.diagram_type == "graph"
    assert ast.direction == MermaidDirection.TD
    assert len(ast.nodes) == 4
    assert len(ast.edges) == 3
    assert len(ast.subgraphs) == 0

    # Check nodes
    node_a = next(n for n in ast.nodes if n.id == "A")
    assert node_a.label == "Client"
    assert node_a.shape == MermaidNodeShape.RECTANGLE

    node_b = next(n for n in ast.nodes if n.id == "B")
    assert node_b.label == "Load Balancer"
    assert node_b.shape == MermaidNodeShape.ROUNDED

    node_c = next(n for n in ast.nodes if n.id == "C")
    assert node_c.label == "API Gateway"
    assert node_c.shape == MermaidNodeShape.DIAMOND

    node_d = next(n for n in ast.nodes if n.id == "D")
    assert node_d.label == "Database"
    assert node_d.shape == MermaidNodeShape.CYLINDER

    # Check edges
    edge_1 = ast.edges[0]
    assert edge_1.source == "A"
    assert edge_1.target == "B"
    assert edge_1.edge_type == MermaidEdgeType.ARROW
    assert edge_1.label is None

    edge_3 = ast.edges[2]
    assert edge_3.source == "C"
    assert edge_3.target == "D"
    assert edge_3.edge_type == MermaidEdgeType.DOTTED
    assert edge_3.label == "Async"


def test_parse_subgraphs(parser: MermaidParser) -> None:
    code = """
    flowchart LR
        subgraph Backend [Backend Services]
            API[API Server]
            Worker[Background Worker]
        end
        Client --> API
        API ===> Worker
    """
    ast = parser.parse(code)

    assert ast.diagram_type == "flowchart"
    assert ast.direction == MermaidDirection.LR
    assert len(ast.subgraphs) == 1

    sub = ast.subgraphs[0]
    assert sub.id == "Backend"
    assert sub.title == "Backend Services"
    assert set(sub.node_ids) == {"API", "Worker"}

    edge_2 = ast.edges[1]
    assert edge_2.source == "API"
    assert edge_2.target == "Worker"
    assert edge_2.edge_type == MermaidEdgeType.THICK


def test_parse_error_no_nodes(parser: MermaidParser) -> None:
    code = """
    %% Just a comment
    """
    with pytest.raises(MermaidParserError):
        parser.parse(code)
