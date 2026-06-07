"""Tests for incremental topological graph building (DNT-487)."""

from __future__ import annotations

from scpsl_vision.domain.direction import Direction
from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.pipeline.graph_builder import GraphBuilder


def test_first_observation_adds_initial_node() -> None:
    builder = GraphBuilder()

    builder.observe(RoomType.LCZ_STRAIGHT, transition=False, direction=None)

    assert [node.room_type for node in builder.graph.nodes] == [RoomType.LCZ_STRAIGHT]
    assert builder.graph.edges == []


def test_same_room_without_transition_does_not_add_duplicate_node() -> None:
    builder = GraphBuilder()

    builder.observe(RoomType.LCZ_STRAIGHT, transition=False, direction=None)
    builder.observe(RoomType.LCZ_STRAIGHT, transition=False, direction=None)

    assert len(builder.graph.nodes) == 1


def test_transition_adds_new_node_and_edge() -> None:
    builder = GraphBuilder()

    builder.observe(RoomType.LCZ_STRAIGHT, transition=False, direction=None)
    builder.observe(RoomType.LCZ_CURVE, transition=True, direction=Direction.RIGHT)

    assert [node.room_type for node in builder.graph.nodes] == [
        RoomType.LCZ_STRAIGHT,
        RoomType.LCZ_CURVE,
    ]
    assert len(builder.graph.edges) == 1
    assert builder.graph.edges[0].source == 0
    assert builder.graph.edges[0].target == 1
    assert builder.graph.edges[0].direction is Direction.RIGHT


def test_transition_without_direction_defaults_to_straight() -> None:
    builder = GraphBuilder()

    builder.observe(RoomType.LCZ_STRAIGHT, transition=False, direction=None)
    builder.observe(RoomType.LCZ_CURVE, transition=True, direction=None)

    assert builder.graph.edges[0].direction is Direction.STRAIGHT
