"""Read and parse the EXILED plugin log.

DNT-480 (consumer side of DNT-479). Parses log lines of the form:

    timestamp | RoomType | pos_x | pos_y | pos_z | rotation_y

plus discrete room-change events. See ``docs/log-protocol.md`` — the single
source of truth for this format, shared with the C# plugin.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass

from scpsl_vision.domain.room_type import RoomType


@dataclass(frozen=True)
class LogTick:
    """One logged server tick: ground-truth room type at a timestamp."""

    timestamp_ms: int
    room_type: RoomType
    pos_x: float
    pos_y: float
    pos_z: float
    rotation_y: float
    is_room_change: bool = False


def read_log(path: str) -> Iterator[LogTick]:
    """Parse the plugin log file into ``LogTick`` records.

    TODO(DNT-480): implement parsing + RoomType.from_exiled mapping.
    """
    raise NotImplementedError("DNT-480: implement EXILED log parsing")
