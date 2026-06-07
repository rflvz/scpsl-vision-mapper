"""Tests for frame-difference transition detection (DNT-485)."""

from __future__ import annotations

import numpy as np

from scpsl_vision.pipeline.transition import is_transition


def test_identical_frames_are_not_transition() -> None:
    frame = np.zeros((8, 8, 3), dtype=np.uint8)

    assert is_transition(frame, frame.copy(), threshold=0.01) is False


def test_large_normalized_difference_is_transition() -> None:
    prev = np.zeros((8, 8, 3), dtype=np.uint8)
    curr = np.full((8, 8, 3), 255, dtype=np.uint8)

    assert is_transition(prev, curr, threshold=0.5) is True


def test_threshold_boundary_is_exclusive() -> None:
    prev = np.zeros((1, 1, 1), dtype=np.uint8)
    curr = np.array([[[128]]], dtype=np.uint8)

    assert is_transition(prev, curr, threshold=128 / 255) is False
