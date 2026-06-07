"""Tests for optical-flow direction estimation (DNT-486)."""

from __future__ import annotations

import numpy as np

from scpsl_vision.domain.direction import Direction
from scpsl_vision.pipeline.optical_flow import direction_from_mean_flow


def test_negative_horizontal_flow_maps_to_left() -> None:
    assert direction_from_mean_flow(dx=-2.0, dy=0.1, min_horizontal=0.5) is Direction.LEFT


def test_positive_horizontal_flow_maps_to_right() -> None:
    assert direction_from_mean_flow(dx=2.0, dy=0.1, min_horizontal=0.5) is Direction.RIGHT


def test_small_horizontal_flow_maps_to_straight() -> None:
    assert direction_from_mean_flow(dx=0.2, dy=2.0, min_horizontal=0.5) is Direction.STRAIGHT


def test_vertical_dominant_flow_maps_to_straight() -> None:
    assert direction_from_mean_flow(dx=1.0, dy=3.0, min_horizontal=0.5) is Direction.STRAIGHT


def test_zero_flow_array_maps_to_straight() -> None:
    flow = np.zeros((4, 4, 2), dtype=np.float32)

    assert direction_from_mean_flow(flow=flow) is Direction.STRAIGHT
