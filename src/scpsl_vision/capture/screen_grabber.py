"""Grab client frames with ``mss``.

DNT-480 (T-020). Captures the SCP:SL client window and yields raw frames with a
capture timestamp, to be matched against the server log by the synchronizer.

``mss`` is an optional dependency (the ``capture`` extra) and needs a real
display, so it is imported lazily inside :func:`grab_frames`. The module itself
imports cleanly without it, which keeps the pure conversion helper unit-testable.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from contextlib import suppress
from dataclasses import dataclass
from queue import Empty, Queue

import numpy as np


@dataclass(frozen=True)
class CapturedFrame:
    """A raw captured frame with the wall-clock timestamp it was taken at."""

    timestamp_ms: int
    image: object  # numpy.ndarray (BGR); typed as object to keep imports lazy


@dataclass(frozen=True)
class CaptureRegion:
    """Absolute desktop rectangle to capture instead of a full monitor."""

    left: int
    top: int
    width: int
    height: int

    def to_mss_monitor(self) -> dict[str, int]:
        """Return the rectangle format expected by ``mss.grab``."""
        return {
            "left": self.left,
            "top": self.top,
            "width": self.width,
            "height": self.height,
        }


def _to_bgr(raw: np.ndarray) -> np.ndarray:
    """Convert an ``mss`` BGRA screenshot array to a contiguous BGR array.

    ``mss`` yields 4-channel BGRA frames; the classifier works in BGR (OpenCV
    convention), so the alpha channel is dropped. ``ascontiguousarray`` makes the
    result safe for downstream OpenCV calls that assume a contiguous buffer.
    """
    return np.ascontiguousarray(raw[..., :3])


def grab_frames(
    monitor_index: int = 1,
    stop_event: threading.Event | None = None,
    max_frames: int | None = None,
    capture_region: CaptureRegion | None = None,
) -> Iterator[CapturedFrame]:
    """Yield BGR frames from the given monitor until stopped.

    The timestamp is taken with the same Unix-epoch clock the EXILED plugin uses
    (``DateTimeOffset.UtcNow.ToUnixTimeMilliseconds()``), so on a single machine
    frames and ticks share a clock — exactly what the T-021 sync spike validates.

    Args:
        monitor_index: index into ``mss().monitors`` (1 = primary monitor).
        stop_event: when set, the loop stops before the next grab.
        max_frames: optional hard cap on the number of frames to yield (mainly
            for the spike session and tests); ``None`` means run until stopped.
        capture_region: optional absolute desktop rectangle. When present, it
            takes precedence over ``monitor_index`` and avoids capturing the
            whole monitor.
    """
    import mss  # lazy: optional dependency, needs a display

    with mss.mss() as sct:
        monitor = capture_region.to_mss_monitor() if capture_region else sct.monitors[monitor_index]
        count = 0
        while True:
            if stop_event is not None and stop_event.is_set():
                return
            if max_frames is not None and count >= max_frames:
                return
            shot = sct.grab(monitor)
            timestamp_ms = time.time_ns() // 1_000_000
            image = _to_bgr(np.asarray(shot))
            yield CapturedFrame(timestamp_ms=timestamp_ms, image=image)
            count += 1


def grab_window_frames(
    window_hwnd: int,
    stop_event: threading.Event | None = None,
    max_frames: int | None = None,
) -> Iterator[CapturedFrame]:
    """Yield BGR frames from a specific window using Windows Graphics Capture.

    Uses the optional ``windows-capture`` package, which streams frames via the
    Windows Graphics Capture API.
    """
    try:
        from windows_capture import Frame, InternalCaptureControl, WindowsCapture
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Windows Graphics Capture requires the capture extra. "
            "Install with: uv sync --extra capture"
        ) from exc

    frame_queue: Queue[CapturedFrame | None] = Queue(maxsize=2)
    capture = WindowsCapture(
        cursor_capture=False,
        draw_border=False,
        monitor_index=None,
        window_hwnd=window_hwnd,
    )

    def on_frame_arrived(frame: Frame, capture_control: InternalCaptureControl) -> None:
        if stop_event is not None and stop_event.is_set():
            capture_control.stop()
            return
        bgr = np.ascontiguousarray(frame.convert_to_bgr().frame_buffer.copy())
        captured = CapturedFrame(timestamp_ms=time.time_ns() // 1_000_000, image=bgr)
        if frame_queue.full():
            with suppress(Empty):
                frame_queue.get_nowait()
        frame_queue.put(captured)

    def on_closed() -> None:
        frame_queue.put(None)

    capture.event(on_frame_arrived)
    capture.event(on_closed)

    control = capture.start_free_threaded()

    count = 0
    try:
        while True:
            if stop_event is not None and stop_event.is_set():
                control.stop()
                return
            if max_frames is not None and count >= max_frames:
                control.stop()
                return
            try:
                captured = frame_queue.get(timeout=0.5)
            except Empty:
                if control.is_finished():
                    return
                continue
            if captured is None:
                return
            yield captured
            count += 1
    finally:
        if not control.is_finished():
            control.stop()
