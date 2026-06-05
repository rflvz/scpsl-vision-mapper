"""Discrete turn direction taken at a transition between rooms.

Edges of the topological graph are annotated with one of these. The direction is
estimated from optical flow at the transition moment (DNT-486).

Pure domain core: no external framework imports.
"""

from __future__ import annotations

from enum import StrEnum


class Direction(StrEnum):
    """Direction the player took when moving from one room to the next."""

    LEFT = "left"
    STRAIGHT = "straight"
    RIGHT = "right"
