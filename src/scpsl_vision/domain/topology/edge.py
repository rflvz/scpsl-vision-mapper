"""A directed transition between two nodes, annotated with a turn direction.

Pure domain core.
"""

from __future__ import annotations

from dataclasses import dataclass

from scpsl_vision.domain.direction import Direction


@dataclass(frozen=True)
class Edge:
    """A transition from ``source`` node to ``target`` node.

    Attributes:
        source: Origin node id.
        target: Destination node id.
        direction: Turn taken during the transition (left / straight / right).
    """

    source: int
    target: int
    direction: Direction
