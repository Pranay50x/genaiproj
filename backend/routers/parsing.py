"""
routers/parsing.py

Phase 5 — Diagram Parsing API

Exposes endpoints for parsing Mermaid.js code into ArchitectureGraph
structures for use in the system design debate state machine.
"""

from fastapi import APIRouter, HTTPException

from core.parsing.graph_compiler import GraphCompiler
from core.parsing.mermaid_parser import MermaidParser, MermaidParserError
from models.mermaid_schemas import MermaidParseRequest, MermaidParseResponse

router = APIRouter(
    prefix="/parsing",
    tags=["Parsing"],
)

# Instantiate the stateless parser and compiler
parser = MermaidParser()
compiler = GraphCompiler()


@router.post("/mermaid", response_model=MermaidParseResponse)
async def parse_mermaid(request: MermaidParseRequest) -> MermaidParseResponse:
    """
    Parse a Mermaid.js diagram and compile it into an ArchitectureGraph.

    This is a stateless, pure-Python operation that avoids external binary
    dependencies (like Node.js) to ensure CI/CD compatibility.
    """
    try:
        ast = parser.parse(request.mermaid_code)
    except MermaidParserError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    except Exception as e:
        # Catch unexpected regex or logic errors gracefully
        raise HTTPException(
            status_code=400, detail=f"Failed to parse Mermaid diagram: {str(e)}"
        ) from e

    graph = compiler.compile(ast)

    return MermaidParseResponse(
        ast=ast,
        graph=graph,
        node_count=len(ast.nodes),
        edge_count=len(ast.edges),
    )
