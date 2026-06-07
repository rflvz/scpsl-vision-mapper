"""Detect room transitions by consecutive-frame difference.

DNT-485. When the mean difference between consecutive frames exceeds a threshold,
a transition is flagged and an edge will be added to the graph. Below the
threshold, the player stays on the current node.
"""

from __future__ import annotations

import cv2
import numpy as np


def is_transition(prev_frame: object, curr_frame: object, threshold: float) -> bool:
    """Return True if the normalized frame-to-frame difference exceeds ``threshold``.

    ``threshold`` is expressed in normalized pixel units: ``0.0`` means no
    difference and ``1.0`` means every channel changed by 255. The boundary is
    exclusive: a difference exactly equal to ``threshold`` is not a transition.
    """
    prev = _to_gray(prev_frame)
    curr = _to_gray(curr_frame)
    if prev.shape != curr.shape:
        curr = cv2.resize(curr, (prev.shape[1], prev.shape[0]))
    diff = cv2.absdiff(prev, curr)
    mean_diff = float(np.mean(diff)) / 255.0
    return mean_diff > threshold


def _to_gray(frame: object) -> np.ndarray:
    arr = np.asarray(frame)
    if arr.ndim == 2:
        return arr.astype(np.uint8, copy=False)
    if arr.ndim == 3 and arr.shape[2] == 1:
        return arr[..., 0].astype(np.uint8, copy=False)
    return cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
