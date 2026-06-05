"""Detect room transitions by consecutive-frame difference.

DNT-485. When the mean difference between consecutive frames exceeds a threshold,
a transition is flagged and an edge will be added to the graph. Below the
threshold, the player stays on the current node.
"""

from __future__ import annotations


def is_transition(prev_frame: object, curr_frame: object, threshold: float) -> bool:
    """Return True if the frame-to-frame difference exceeds ``threshold``.

    TODO(DNT-485): implement with OpenCV frame differencing.
    """
    raise NotImplementedError("DNT-485: implement frame-difference transition detection")
