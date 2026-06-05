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

        TODO(DNT-487): add node on first observation; on transition, add the new
        node and connect it with the estimated direction.
        """
        raise NotImplementedError("DNT-487: implement graph growth logic")
