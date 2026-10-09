# pyright: reportUnknownMemberType=false, reportUnknownVariableType=false, reportUnknownArgumentType=false
"""
tests/test_parsing_api.py
"""

from fastapi.testclient import TestClient

from main import app

client = TestClient(app)


def test_parse_mermaid_api_success() -> None:
    code = """
    graph TD
        Client --> Gateway[API Gateway]
        Gateway --> Auth(Auth Service)
        Gateway --> Users(Users Service)
        Auth --> DB[(Users DB)]
        Users --> DB
    """

    response = client.post(
        "/parsing/mermaid",
        json={"mermaid_code": code},
    )

    assert response.status_code == 200
    data = response.json()

    assert data["node_count"] == 5
    assert data["edge_count"] == 4

    ast = data["ast"]
    assert ast["diagram_type"] == "graph"
    assert ast["direction"] == "TD"
    assert len(ast["nodes"]) == 5

    graph = data["graph"]
    assert len(graph["nodes"]) == 5
    assert len(graph["edges"]) == 4

    # Verify type inference
    db_node = next(n for n in graph["nodes"] if n["id"] == "DB")
    assert db_node["node_type"] == "database"


def test_parse_mermaid_api_failure() -> None:
    # Invalid or empty code
    code = "%% just a comment"

    response = client.post(
        "/parsing/mermaid",
        json={"mermaid_code": code},
    )

    assert response.status_code == 400
    data = response.json()
    assert "No valid Mermaid graph found" in data["detail"]


def test_parse_mermaid_api_validation_error() -> None:
    # Too short
    response = client.post(
        "/parsing/mermaid",
        json={"mermaid_code": "graph"},
    )
    assert response.status_code == 422
