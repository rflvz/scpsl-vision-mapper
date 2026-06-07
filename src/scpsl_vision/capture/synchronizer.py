"""Match captured frames to server-log ticks by timestamp.

DNT-480. Pairs each ``CapturedFrame`` with the nearest ``LogTick`` within a
tolerance window (default ±100ms) so frames get the ground-truth ``RoomType``
label with zero manual annotation.
"""

from __future__ import annotations

import bisect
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
    sync_delta_ms: int = 0


def synchronize(
    frames: Iterable[CapturedFrame],
    ticks: Iterable[LogTick],
    tolerance_ms: int = 100,
) -> Iterator[LabeledFrame]:
    """Yield labeled frames by nearest-timestamp matching within tolerance.

    For each frame, find the LogTick whose timestamp is closest.
    If the delta is within ``tolerance_ms`` (inclusive), yield a LabeledFrame.
    If no tick is within tolerance, the frame is silently discarded.

    Tie-breaking rule: when two ticks are equidistant, the earlier tick wins.
    """
    # Materialise ticks once — the stream may not be re-iterable, and we need
    # random access for the binary search.
    sorted_ticks = sorted(ticks, key=lambda t: t.timestamp_ms)

    if not sorted_ticks:
        return  # nothing to match against; discard every frame

    # Extract timestamps into a plain list for bisect.
    timestamps = [t.timestamp_ms for t in sorted_ticks]

    for frame in frames:
        best_tick = _find_nearest_tick(frame.timestamp_ms, sorted_ticks, timestamps, tolerance_ms)
        if best_tick is not None:
            yield LabeledFrame(
                frame=frame,
                room_type=best_tick.room_type,
                is_transition=best_tick.is_room_change,
                sync_delta_ms=abs(best_tick.timestamp_ms - frame.timestamp_ms),
            )


def _find_nearest_tick(
    frame_ts: int,
    sorted_ticks: list[LogTick],
    timestamps: list[int],
    tolerance_ms: int,
) -> LogTick | None:
    """Return the nearest tick within tolerance, or None if none qualifies.

    Uses ``bisect_left`` to find the insertion point, then checks the
    immediate neighbours (one on each side). If both are equidistant, the
    earlier one (lower index) is returned per the tie-breaking rule.
    """
    idx = bisect.bisect_left(timestamps, frame_ts)

    candidates: list[tuple[int, int]] = []  # (delta, index)

    # Candidate to the right (idx)
    if idx < len(sorted_ticks):
        delta_right = abs(sorted_ticks[idx].timestamp_ms - frame_ts)
        candidates.append((delta_right, idx))

    # Candidate to the left (idx - 1)
    if idx > 0:
        delta_left = abs(sorted_ticks[idx - 1].timestamp_ms - frame_ts)
        candidates.append((delta_left, idx - 1))

    if not candidates:
        return None

    # Sort by (delta, index) — smaller delta first; on tie, smaller index wins.
    candidates.sort(key=lambda c: (c[0], c[1]))
    best_delta, best_idx = candidates[0]

    if best_delta <= tolerance_ms:
        return sorted_ticks[best_idx]
    return None
