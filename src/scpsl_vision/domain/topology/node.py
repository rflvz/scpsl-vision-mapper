"""A node in the topological graph: an instance of a room along the route.

A node is NOT a room type itself; it is a concrete room the player visited,
*classified* as a ``RoomType``. Two distinct corridors are two nodes that may
share the same ``RoomType``.

Pure domain core.
"""

from __future__ import annotations

from dataclasses import dataclass

from scpsl_vision.domain.room_type import RoomType


@dataclass(frozen=True)
class Node:
    """A visited room.

    Attributes:
        id: Stable identifier within a single run (monotonic counter).
        room_type: The class assigned by the classifier.
    """

    id: int
    room_type: RoomType
