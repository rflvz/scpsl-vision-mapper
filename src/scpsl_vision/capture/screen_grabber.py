"""Grab client frames with ``mss``.

DNT-480. Captures the SCP:SL client window and yields raw frames with a capture
timestamp, to be matched against the server log by the synchronizer.
"""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass


@dataclass(frozen=True)
class CapturedFrame:
    """A raw captured frame with the wall-clock timestamp it was taken at."""

    timestamp_ms: int
    image: object  # numpy.ndarray (BGR); typed as object to keep imports lazy


def grab_frames(monitor: int = 1) -> Iterator[CapturedFrame]:
    """Yield frames from the given monitor until stopped.

    TODO(DNT-480): implement with ``mss``.
    """
    raise NotImplementedError("DNT-480: implement mss capture loop")
