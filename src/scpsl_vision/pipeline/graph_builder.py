"""Build the topological graph from classification + transition + direction.

DNT-487. Consumes the pure ``TopologicalGraph`` domain model and grows it as the
player advances. The NetworkX adapter for rendering lives in ``visualization``.
"""

from __future__ import annotations

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.domain.topology.graph import TopologicalGraph


class GraphBuilder:
    """Incrementally builds the route graph from pipeline signals."""

    def __init__(self) -> None:
        self.graph = TopologicalGraph()

    def observe(self, room_type: RoomType, transition: bool, direction: Direction | None) -> None:
        """Update the graph with the latest classification and transition signal.

        The first observation creates the starting node. Non-transition frames
        refresh the current-room classification but do not create duplicate
        nodes. Transition frames create a new node and connect the previous
        current node to it. Missing direction defaults to ``STRAIGHT`` so the
        graph remains connected even if optical flow is inconclusive.
        """
        current = self.graph.current
        if current is None:
            self.graph.add_node(room_type)
            return

        if not transition:
            return

        target = self.graph.add_node(room_type)
        self.graph.add_edge(current, target, direction or Direction.STRAIGHT)
