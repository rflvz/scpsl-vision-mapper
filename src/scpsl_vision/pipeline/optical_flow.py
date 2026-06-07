"""Estimate turn direction at a transition via optical flow.

DNT-486. Computes optical flow at the transition moment and maps the dominant
flow to a discrete ``Direction`` (left / straight / right) for edge annotation.
"""

from __future__ import annotations

import cv2
import numpy as np

from scpsl_vision.domain.direction import Direction


def estimate_direction(
    prev_frame: object,
    curr_frame: object,
    *,
    min_horizontal: float = 0.5,
) -> Direction:
    """Map dominant optical flow to a discrete turn direction.

    Farneback flow produces per-pixel ``dx, dy`` vectors. We collapse them to a
    robust median flow and only call left/right when horizontal motion is both
    large enough and dominant over vertical motion. That avoids false turns when
    the player walks straight and most motion is forward/backward expansion.
    """
    prev = _to_gray(prev_frame)
    curr = _to_gray(curr_frame)
    if prev.shape != curr.shape:
        curr = cv2.resize(curr, (prev.shape[1], prev.shape[0]))
    initial_flow = np.zeros((*prev.shape, 2), dtype=np.float32)
    flow = cv2.calcOpticalFlowFarneback(
        prev,
        curr,
        initial_flow,
        pyr_scale=0.5,
        levels=3,
        winsize=15,
        iterations=3,
        poly_n=5,
        poly_sigma=1.2,
        flags=0,
    )
    return direction_from_mean_flow(flow=flow, min_horizontal=min_horizontal)


def direction_from_mean_flow(
    *,
    flow: np.ndarray | None = None,
    dx: float | None = None,
    dy: float | None = None,
    min_horizontal: float = 0.5,
) -> Direction:
    """Classify a flow vector or flow field into left/straight/right."""
    if flow is not None:
        dx = float(np.median(flow[..., 0]))
        dy = float(np.median(flow[..., 1]))
    if dx is None or dy is None:
        raise ValueError("provide either flow or both dx and dy")

    if abs(dx) < min_horizontal or abs(dx) <= abs(dy):
        return Direction.STRAIGHT
    return Direction.LEFT if dx < 0 else Direction.RIGHT


def _to_gray(frame: object) -> np.ndarray:
    arr = np.asarray(frame)
    if arr.ndim == 2:
        return arr.astype(np.uint8, copy=False)
    if arr.ndim == 3 and arr.shape[2] == 1:
        return arr[..., 0].astype(np.uint8, copy=False)
    return cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
