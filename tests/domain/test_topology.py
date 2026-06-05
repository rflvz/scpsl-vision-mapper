"""Tests for the pure topological graph model."""

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.domain.topology.graph import TopologicalGraph


def test_add_node_assigns_monotonic_ids():
    graph = TopologicalGraph()
    a = graph.add_node(RoomType.LCZ_STRAIGHT)
    b = graph.add_node(RoomType.LCZ_CURVE)
    assert (a.id, b.id) == (0, 1)
    assert graph.current is b


def test_add_edge_records_direction():
    graph = TopologicalGraph()
    a = graph.add_node(RoomType.LCZ_STRAIGHT)
    b = graph.add_node(RoomType.LCZ_T_CROSS)
    edge = graph.add_edge(a, b, Direction.RIGHT)
    assert edge.source == a.id
    assert edge.target == b.id
    assert edge.direction is Direction.RIGHT
    assert graph.edges == [edge]


def test_empty_graph_has_no_current_node():
    assert TopologicalGraph().current is None
