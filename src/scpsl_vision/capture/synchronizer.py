"""Match captured frames to server-log ticks by timestamp.

DNT-480. Pairs each ``CapturedFrame`` with the nearest ``LogTick`` within a
tolerance window (default ±100ms) so frames get the ground-truth ``RoomType``
label with zero manual annotation.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
from dataclasses import dataclass

from scpsl_vision.capture.log_reader import LogTick
from scpsl_vision.capture.screen_grabber import CapturedFrame
from scpsl_vision.domain.room_type import RoomType


@dataclass(frozen=True)
class LabeledFrame:
    """A captured frame paired with its ground-truth room type."""

    frame: CapturedFrame
    room_type: RoomType
    is_transition: bool


def synchronize(
    frames: Iterable[CapturedFrame],
    ticks: Iterable[LogTick],
    tolerance_ms: int = 100,
) -> Iterator[LabeledFrame]:
    """Yield labeled frames by nearest-timestamp matching within tolerance.

    TODO(DNT-480): implement the ±tolerance matching buffer.
    """
    raise NotImplementedError("DNT-480: implement timestamp synchronization")
