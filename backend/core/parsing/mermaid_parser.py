"""
core/parsing/mermaid_parser.py

Phase 5 — Pure-Python Mermaid.js Parser

Parses Mermaid graph and flowchart diagrams into a structured
Abstract Syntax Tree (MermaidAST). Does not rely on Node.js or
external binaries, making it CI/CD friendly.
"""

from __future__ import annotations

import re

from models.mermaid_schemas import (
    MermaidAST,
    MermaidDirection,
    MermaidEdge,
    MermaidEdgeType,
    MermaidNode,
    MermaidNodeShape,
    MermaidSubgraph,
)


class MermaidParserError(Exception):
    """Raised when Mermaid parsing fails."""


class MermaidParser:
    """
    Pure-Python parser for Mermaid.js graph/flowchart diagrams.
    Converts Mermaid source code into a structured MermaidAST.
    """

    HEADER_REGEX = re.compile(
        r"^\s*(graph|flowchart)\s+(TD|TB|BT|RL|LR)\s*$", re.IGNORECASE
    )

    # Matches edges like -->, ---, ==>, -.->, -->|label|, -- label -->
    EDGE_SPLIT_REGEX = re.compile(
        r"("
        r"-->\s*\|[^|]+\||"
        r"---\s*\|[^|]+\||"
        r"==>\s*\|[^|]+\||"
        r"-\.->\s*\|[^|]+\||"
        r"--\s+.+?\s+-->|"
        r"==\s+.+?\s+==>|"
        r"-\.\s+.+?\s+\.->|"
        r"-->|---|==>|-.->"
        r")"
    )

    NODE_REGEX = re.compile(
        r"^([a-zA-Z0-9_-]+)(?:(\[\[|\[\(|\(\(|\[\/|\[\\|\{\{|\(|\[|>|\{)(.*?)(]]|\)]|\)\)|/]|\]\]|\}\}|\)|\]|\}))?$"
    )

    SUBGRAPH_REGEX = re.compile(r"^subgraph\s+([a-zA-Z0-9_-]+)(?:\s+\[(.+)\])?$", re.IGNORECASE)
    END_REGEX = re.compile(r"^end$", re.IGNORECASE)

    def __init__(self) -> None:
        self.nodes: dict[str, MermaidNode] = {}
        self.edges: list[MermaidEdge] = []
        self.subgraphs: dict[str, MermaidSubgraph] = {}
        self._subgraph_stack: list[str] = []
        self.diagram_type: str = "graph"
        self.direction: MermaidDirection = MermaidDirection.TD
        self._parsed_header: bool = False

    def parse(self, code: str) -> MermaidAST:
        """Parse Mermaid diagram code into an AST."""
        self._reset()

        lines = code.splitlines()
        for line in lines:
            line = line.strip()
            # Remove comments
            if "%%" in line:
                line = line.split("%%", 1)[0].strip()

            if not line:
                continue

            if not self._parsed_header:
                m = self.HEADER_REGEX.match(line)
                if m:
                    self.diagram_type = m.group(1).lower()
                    self.direction = MermaidDirection(m.group(2).upper())
                    self._parsed_header = True
                    continue
                else:
                    # If first non-empty line isn't a header, default to graph TD
                    self._parsed_header = True

            # Handle classDef / style / class (ignore for now)
            lower_line = line.lower()
            if (
                lower_line.startswith("classdef ")
                or lower_line.startswith("style ")
                or lower_line.startswith("class ")
            ):
                continue

            # Subgraphs
            sm = self.SUBGRAPH_REGEX.match(line)
            if sm:
                sub_id = sm.group(1)
                sub_title = sm.group(2) or sub_id
                # Remove quotes from title
                if sub_title.startswith('"') and sub_title.endswith('"'):
                    sub_title = sub_title[1:-1]

                self.subgraphs[sub_id] = MermaidSubgraph(
                    id=sub_id, title=sub_title, node_ids=[]
                )
                self._subgraph_stack.append(sub_id)
                continue

            em = self.END_REGEX.match(line)
            if em:
                if self._subgraph_stack:
                    self._subgraph_stack.pop()
                continue

            # Parse nodes and edges
            self._parse_statement(line)

        if not self._parsed_header and not self.nodes:
            raise MermaidParserError("No valid Mermaid graph found in the provided code.")

        return MermaidAST(
            diagram_type=self.diagram_type,
            direction=self.direction,
            nodes=list(self.nodes.values()),
            edges=self.edges,
            subgraphs=list(self.subgraphs.values()),
        )

    def _reset(self) -> None:
        self.nodes.clear()
        self.edges.clear()
        self.subgraphs.clear()
        self._subgraph_stack.clear()
        self.diagram_type = "graph"
        self.direction = MermaidDirection.TD
        self._parsed_header = False

    def _parse_statement(self, line: str) -> None:
        parts = self.EDGE_SPLIT_REGEX.split(line)
        parts = [p.strip() for p in parts if p.strip()]

        if not parts:
            return

        if len(parts) == 1:
            node = self._parse_node(parts[0])
            self._add_node(node)
            return

        current_node_str = parts[0]
        current_node = self._parse_node(current_node_str)
        self._add_node(current_node)

        i = 1
        while i < len(parts) - 1:
            edge_str = parts[i]
            next_node_str = parts[i + 1]

            next_node = self._parse_node(next_node_str)
            self._add_node(next_node)

            edge_type, edge_label = self._parse_edge(edge_str)
            self.edges.append(
                MermaidEdge(
                    source=current_node.id,
                    target=next_node.id,
                    label=edge_label,
                    edge_type=edge_type,
                )
            )

            current_node = next_node
            i += 2

    def _add_node(self, node: MermaidNode) -> None:
        if node.id in self.nodes:
            existing = self.nodes[node.id]
            # Merge: if existing label is same as ID but new one has a real label, update
            new_label = node.label
            new_shape = node.shape

            if existing.label == existing.id and node.label != node.id:
                new_label = node.label
                new_shape = node.shape
            elif existing.label != existing.id and node.label == node.id:
                new_label = existing.label
                new_shape = existing.shape

            self.nodes[node.id] = MermaidNode(
                id=node.id, label=new_label, shape=new_shape
            )
        else:
            self.nodes[node.id] = node

        # Add to active subgraph
        if self._subgraph_stack:
            active_sub = self._subgraph_stack[-1]
            sub = self.subgraphs[active_sub]
            # Replace subgraph object with a new instance containing the appended node ID
            # (since Pydantic models with frozen=True prevent mutation of fields directly,
            # though appending to a list field technically bypasses the freeze).
            if node.id not in sub.node_ids:
                sub.node_ids.append(node.id)

    @classmethod
    def _parse_node(cls, text: str) -> MermaidNode:
        m = cls.NODE_REGEX.match(text)
        if not m:
            return MermaidNode(id=text, label=text, shape=MermaidNodeShape.DEFAULT)

        node_id = m.group(1)
        shape_left = m.group(2)
        label = m.group(3)

        if not shape_left:
            return MermaidNode(id=node_id, label=node_id, shape=MermaidNodeShape.DEFAULT)

        shape_map = {
            "[": MermaidNodeShape.RECTANGLE,
            "(": MermaidNodeShape.ROUNDED,
            "([": MermaidNodeShape.STADIUM,
            "((": MermaidNodeShape.CIRCLE,
            "{": MermaidNodeShape.DIAMOND,
            "[{": MermaidNodeShape.CYLINDER,
            "[(": MermaidNodeShape.CYLINDER,
            "[/": MermaidNodeShape.PARALLELOGRAM,
            "[\\": MermaidNodeShape.PARALLELOGRAM_ALT,
            "[[": MermaidNodeShape.SUBROUTINE,
            ">": MermaidNodeShape.ASYMMETRIC,
            "{{": MermaidNodeShape.HEXAGON,
        }
        shape = shape_map.get(shape_left, MermaidNodeShape.DEFAULT)

        if label and label.startswith('"') and label.endswith('"'):
            label = label[1:-1]

        return MermaidNode(id=node_id, label=label or node_id, shape=shape)

    @classmethod
    def _parse_edge(cls, edge_str: str) -> tuple[MermaidEdgeType, str | None]:
        # check -->|label|
        m = re.match(r"^(-->|---|==>|-.->)\s*\|([^|]+)\|$", edge_str)
        if m:
            base = m.group(1)
            label = m.group(2).strip()
        else:
            # check -- label -->
            m = re.match(r"^(--|==|-\.)\s+(.+?)\s+(-->|==>|\.->)$", edge_str)
            if m:
                base = m.group(1) + m.group(3)
                label = m.group(2).strip()
            else:
                base = edge_str
                label = None

        if "-" in base and "." in base:
            return MermaidEdgeType.DOTTED, label
        elif "==" in base:
            return MermaidEdgeType.THICK, label
        elif "-->" in base or "->" in base:
            return MermaidEdgeType.ARROW, label
        else:
            return MermaidEdgeType.OPEN, label
