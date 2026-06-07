"""Tests for capture/synchronizer.synchronize — DNT-480.

Uses synthetic CapturedFrame and LogTick objects; no live server needed.
"""

from __future__ import annotations

from scpsl_vision.capture.log_reader import LogTick
from scpsl_vision.capture.screen_grabber import CapturedFrame
from scpsl_vision.capture.synchronizer import LabeledFrame, synchronize
from scpsl_vision.domain.room_type import RoomType

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STRAIGHT = RoomType.LCZ_STRAIGHT
CURVE = RoomType.LCZ_CURVE


def make_frame(ts: int) -> CapturedFrame:
    """Create a CapturedFrame with a dummy image object."""
    return CapturedFrame(timestamp_ms=ts, image=object())


def make_tick(ts: int, room: RoomType = STRAIGHT, is_change: bool = False) -> LogTick:
    """Create a LogTick with sensible defaults."""
    return LogTick(
        timestamp_ms=ts,
        room_type=room,
        pos_x=0.0,
        pos_y=0.0,
        pos_z=0.0,
        rotation_y=0.0,
        is_room_change=is_change,
    )


def sync(
    frames: list[CapturedFrame],
    ticks: list[LogTick],
    tolerance_ms: int = 100,
) -> list[LabeledFrame]:
    return list(synchronize(frames, ticks, tolerance_ms))


# ---------------------------------------------------------------------------
# T-004 tests (RED phase)
# ---------------------------------------------------------------------------


def test_frame_within_tolerance_is_matched() -> None:
    """A frame within tolerance of a tick produces a LabeledFrame."""
    frame = make_frame(1000)
    tick = make_tick(1050)  # delta = 50ms < 100ms tolerance
    result = sync([frame], [tick])
    assert len(result) == 1
    labeled = result[0]
    assert isinstance(labeled, LabeledFrame)
    assert labeled.frame is frame
    assert labeled.room_type is STRAIGHT
    assert labeled.is_transition is False
    assert labeled.sync_delta_ms == 50


def test_frame_outside_tolerance_is_discarded() -> None:
    """A frame whose nearest tick is outside tolerance is not yielded."""
    frame = make_frame(1000)
    tick = make_tick(1200)  # delta = 200ms > 100ms tolerance
    result = sync([frame], [tick])
    assert result == []


def test_frame_exactly_on_tolerance_boundary_is_kept() -> None:
    """delta == tolerance_ms is inclusive; frame should be matched."""
    frame = make_frame(1000)
    tick = make_tick(1100)  # delta = exactly 100ms
    result = sync([frame], [tick], tolerance_ms=100)
    assert len(result) == 1
    assert result[0].frame is frame


def test_tie_between_equidistant_ticks_chooses_earlier() -> None:
    """When two ticks are equidistant from the frame, the earlier one is chosen."""
    frame = make_frame(1000)
    tick_early = make_tick(950, room=STRAIGHT)   # delta = 50ms
    tick_late = make_tick(1050, room=CURVE)       # delta = 50ms (tie)
    result = sync([frame], [tick_early, tick_late])
    assert len(result) == 1
    assert result[0].room_type is STRAIGHT  # earlier tick wins


def test_empty_ticks_stream_discards_all_frames() -> None:
    """With no ticks, every frame is discarded."""
    frames = [make_frame(1000), make_frame(2000)]
    result = sync(frames, [])
    assert result == []


def test_is_transition_propagated_from_is_room_change_true() -> None:
    """is_transition=True when the matched tick has is_room_change=True."""
    frame = make_frame(1000)
    tick = make_tick(1010, room=CURVE, is_change=True)
    result = sync([frame], [tick])
    assert len(result) == 1
    assert result[0].is_transition is True
    assert result[0].room_type is CURVE


def test_is_transition_false_for_normal_tick() -> None:
    """is_transition=False for a normal (non-room-change) tick."""
    frame = make_frame(1000)
    tick = make_tick(1010, is_change=False)
    result = sync([frame], [tick])
    assert len(result) == 1
    assert result[0].is_transition is False


def test_frame_before_all_ticks_is_discarded() -> None:
    """A frame timestamped before any tick (delta > tolerance) is discarded."""
    frame = make_frame(500)
    tick = make_tick(700)  # delta = 200ms
    result = sync([frame], [tick], tolerance_ms=100)
    assert result == []


def test_multiple_frames_each_matched_to_nearest_tick() -> None:
    """Each of several frames is independently matched to its nearest tick."""
    frame_a = make_frame(1000)
    frame_b = make_frame(2000)
    tick_a = make_tick(1020, room=STRAIGHT)
    tick_b = make_tick(1980, room=CURVE)
    result = sync([frame_a, frame_b], [tick_a, tick_b])
    assert len(result) == 2
    assert result[0].room_type is STRAIGHT
    assert result[1].room_type is CURVE


def test_frame_matched_to_closer_of_two_ticks() -> None:
    """A frame picks the closest tick even when both are within tolerance."""
    frame = make_frame(1000)
    tick_far = make_tick(950, room=STRAIGHT)    # delta = 50ms
    tick_close = make_tick(1010, room=CURVE)    # delta = 10ms (closer)
    result = sync([frame], [tick_far, tick_close])
    assert len(result) == 1
    assert result[0].room_type is CURVE  # closer tick wins
    assert result[0].sync_delta_ms == 10
