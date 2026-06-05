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

# Number of fields expected for each line type.
_TICK_FIELD_COUNT = 6
_MARKER_FIELD_COUNT = 8
_ROOM_CHANGE_SENTINEL = "ROOM_CHANGE"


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

    Tick line format (6 fields, pipe-separated):
        timestamp|RoomType|pos_x|pos_y|pos_z|rotation_y

    Room-change marker format (8 fields):
        timestamp|ROOM_CHANGE|old_room|new_room|pos_x|pos_y|pos_z|rotation_y

    Raises:
        ValueError: on unknown RoomType string or wrong field count (includes
            the 1-based line number in the message).
    """
    with open(path, encoding="utf-8") as fh:
        for line_number, raw_line in enumerate(fh, start=1):
            line = raw_line.strip()
            if not line:
                # Skip blank lines (trailing newlines, empty lines).
                continue

            fields = line.split("|")

            if len(fields) >= 2 and fields[1] == _ROOM_CHANGE_SENTINEL:
                # --- Room-change marker line ---
                if len(fields) != _MARKER_FIELD_COUNT:
                    raise ValueError(
                        f"line {line_number}: ROOM_CHANGE marker must have "
                        f"{_MARKER_FIELD_COUNT} fields, got {len(fields)}: {line!r}"
                    )
                timestamp_ms = int(fields[0])
                # field[2] = old_room (not stored in LogTick)
                room_type = RoomType.from_exiled(fields[3])  # new_room
                pos_x = float(fields[4])
                pos_y = float(fields[5])
                pos_z = float(fields[6])
                rotation_y = float(fields[7])
                yield LogTick(
                    timestamp_ms=timestamp_ms,
                    room_type=room_type,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    pos_z=pos_z,
                    rotation_y=rotation_y,
                    is_room_change=True,
                )
            else:
                # --- Normal tick line ---
                if len(fields) != _TICK_FIELD_COUNT:
                    raise ValueError(
                        f"line {line_number}: tick line must have "
                        f"{_TICK_FIELD_COUNT} fields, got {len(fields)}: {line!r}"
                    )
                timestamp_ms = int(fields[0])
                room_type = RoomType.from_exiled(fields[1])
                pos_x = float(fields[2])
                pos_y = float(fields[3])
                pos_z = float(fields[4])
                rotation_y = float(fields[5])
                yield LogTick(
                    timestamp_ms=timestamp_ms,
                    room_type=room_type,
                    pos_x=pos_x,
                    pos_y=pos_y,
                    pos_z=pos_z,
                    rotation_y=rotation_y,
                    is_room_change=False,
                )
