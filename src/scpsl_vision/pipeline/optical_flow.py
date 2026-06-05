"""Estimate turn direction at a transition via optical flow.

DNT-486. Computes optical flow at the transition moment and maps the dominant
flow to a discrete ``Direction`` (left / straight / right) for edge annotation.
"""

from __future__ import annotations

from scpsl_vision.domain.direction import Direction


def estimate_direction(prev_frame: object, curr_frame: object) -> Direction:
    """Map dominant optical flow to a discrete turn direction.

    TODO(DNT-486): implement with OpenCV optical flow.
    """
    raise NotImplementedError("DNT-486: implement optical-flow direction estimation")
