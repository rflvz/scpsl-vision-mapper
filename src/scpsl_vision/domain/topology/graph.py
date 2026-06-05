"""The topological graph: the stable truth of the system.

This is a pure, framework-free model of the player's route. It deliberately holds
NO geometry, NO coordinates, NO distances — the map is topological, not metric.

The NetworkX-backed builder and live renderer (DNT-487) live in the outer layers
and consume this model; this model never imports them.

Pure domain core.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.domain.topology.edge import Edge
from scpsl_vision.domain.topology.node import Node


@dataclass
class TopologicalGraph:
    """Append-only graph of the route as it is discovered.

    Nodes are visited rooms; edges are directed transitions between them.
    """

    nodes: list[Node] = field(default_factory=list)
    edges: list[Edge] = field(default_factory=list)
    _next_id: int = 0

    def add_node(self, room_type: RoomType) -> Node:
        """Create and append a new node for a visited room. Returns it."""
        node = Node(id=self._next_id, room_type=room_type)
        self.nodes.append(node)
        self._next_id += 1
        return node

    def add_edge(self, source: Node, target: Node, direction: Direction) -> Edge:
        """Connect two existing nodes with a directed, annotated transition."""
        edge = Edge(source=source.id, target=target.id, direction=direction)
        self.edges.append(edge)
        return edge

    @property
    def current(self) -> Node | None:
        """The most recently added node, i.e. where the player is now."""
        return self.nodes[-1] if self.nodes else None
