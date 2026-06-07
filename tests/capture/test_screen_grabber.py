"""Tests for capture/screen_grabber.grab_frames — DNT-480, T-020.

``mss`` needs a real display, so the live capture loop is exercised with a fake
``mss`` module injected via ``sys.modules``. The pure BGRA->BGR conversion is
tested directly. No game, no server, no real screen required.
"""

from __future__ import annotations

import sys
import threading
import types

import numpy as np

from scpsl_vision.capture.screen_grabber import (
    CapturedFrame,
    CaptureRegion,
    _to_bgr,
    grab_frames,
)

# ---------------------------------------------------------------------------
# _to_bgr — pure conversion
# ---------------------------------------------------------------------------


def test_to_bgr_drops_alpha_channel() -> None:
    bgra = np.zeros((2, 3, 4), dtype=np.uint8)
    bgr = _to_bgr(bgra)
    assert bgr.shape == (2, 3, 3)


def test_to_bgr_preserves_color_order() -> None:
    bgra = np.array([[[1, 2, 3, 255]]], dtype=np.uint8)
    bgr = _to_bgr(bgra)
    assert list(bgr[0, 0]) == [1, 2, 3]


# ---------------------------------------------------------------------------
# grab_frames — loop behaviour with a fake mss
# ---------------------------------------------------------------------------


class _FakeShot:
    """Stands in for an mss ScreenShot: convertible to a BGRA ndarray."""

    def __init__(self, width: int = 4, height: int = 3) -> None:
        self._arr = np.zeros((height, width, 4), dtype=np.uint8)

    def __array__(self, dtype: object = None) -> np.ndarray:
        return self._arr


class _FakeSct:
    def __init__(self) -> None:
        self.monitors = [{"all": True}, {"mon": 1}, {"mon": 2}]
        self.grab_calls = 0
        self.last_grab_target: object | None = None

    def __enter__(self) -> _FakeSct:
        return self

    def __exit__(self, *exc: object) -> None:
        return None

    def grab(self, monitor: object) -> _FakeShot:
        self.grab_calls += 1
        self.last_grab_target = monitor
        return _FakeShot()


def _install_fake_mss(monkeypatch, sct: _FakeSct) -> None:
    fake = types.ModuleType("mss")
    fake.mss = lambda: sct  # type: ignore[attr-defined]
    monkeypatch.setitem(sys.modules, "mss", fake)


def test_grab_frames_stops_after_max_frames(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)

    frames = list(grab_frames(monitor_index=1, max_frames=3))

    assert len(frames) == 3
    assert all(isinstance(f, CapturedFrame) for f in frames)


def test_grab_frames_yields_bgr_images(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)

    frames = list(grab_frames(monitor_index=1, max_frames=2))

    for f in frames:
        assert f.image.shape == (3, 4, 3)  # (H, W, BGR)


def test_grab_frames_timestamps_are_non_decreasing(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)

    frames = list(grab_frames(monitor_index=1, max_frames=5))
    timestamps = [f.timestamp_ms for f in frames]

    assert timestamps == sorted(timestamps)


def test_grab_frames_stops_on_event(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)
    stop = threading.Event()
    stop.set()  # already set → should yield nothing

    frames = list(grab_frames(monitor_index=1, stop_event=stop))

    assert frames == []


def test_grab_frames_can_capture_explicit_region(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)
    region = CaptureRegion(left=10, top=20, width=640, height=480)

    frames = list(grab_frames(monitor_index=1, capture_region=region, max_frames=1))

    assert len(frames) == 1
    assert sct.last_grab_target == {
        "left": 10,
        "top": 20,
        "width": 640,
        "height": 480,
    }


def test_grab_frames_uses_monitor_when_region_is_absent(monkeypatch) -> None:
    sct = _FakeSct()
    _install_fake_mss(monkeypatch, sct)

    frames = list(grab_frames(monitor_index=2, max_frames=1))

    assert len(frames) == 1
    assert sct.last_grab_target == {"mon": 2}
