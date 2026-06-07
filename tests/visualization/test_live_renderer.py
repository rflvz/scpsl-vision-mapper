"""Tests for NetworkX adapter used by the live renderer (DNT-487)."""

from __future__ import annotations

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.domain.topology.graph import TopologicalGraph
from scpsl_vision.visualization.live_renderer import to_networkx


def test_to_networkx_preserves_nodes_and_edges() -> None:
    graph = TopologicalGraph()
    a = graph.add_node(RoomType.LCZ_STRAIGHT)
    b = graph.add_node(RoomType.LCZ_CURVE)
    graph.add_edge(a, b, Direction.LEFT)

    nx_graph = to_networkx(graph)

    assert list(nx_graph.nodes) == [0, 1]
    assert nx_graph.nodes[0]["room_type"] == "LczStraight"
    assert nx_graph.nodes[1]["label"] == "1:LczCurve"
    assert list(nx_graph.edges) == [(0, 1)]
    assert nx_graph.edges[0, 1]["direction"] == "left"
