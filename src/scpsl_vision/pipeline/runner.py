"""Orchestrate the live inference pipeline.

DNT-487. Wires capture -> classifier -> transition detection -> direction
estimation -> graph builder -> live renderer, per the inference diagram in
CLAUDE.md. This is orchestration only; all logic lives in the modules it calls.
"""

from __future__ import annotations

import time

from scpsl_vision.capture.screen_grabber import CaptureRegion, grab_frames
from scpsl_vision.capture.window_capture import find_window_for_process, try_focus_window
from scpsl_vision.config.settings import PipelineSettings
from scpsl_vision.dataset.cleaning import is_dark
from scpsl_vision.pipeline.graph_builder import GraphBuilder
from scpsl_vision.pipeline.optical_flow import estimate_direction
from scpsl_vision.pipeline.room_classifier import RoomClassifier
from scpsl_vision.pipeline.transition import is_transition
from scpsl_vision.visualization.live_renderer import render


def run(settings: PipelineSettings) -> None:
    """Run the real-time pipeline until stopped.

    Wires capture → classifier → transition → graph builder → renderer.
    """
    if not settings.checkpoint_path.is_file():
        raise FileNotFoundError(
            f"pipeline checkpoint_path does not exist: {settings.checkpoint_path}. "
            "Train the classifier first with scripts/train_classifier.py."
        )

    classifier = RoomClassifier(settings.checkpoint_path)
    builder = GraphBuilder()
    capture_region = _resolve_capture_region(settings)
    interval_s = 1.0 / settings.fps if settings.fps > 0 else 0.0
    previous_frame: object | None = None

    try:
        for captured in grab_frames(
            monitor_index=settings.monitor_index,
            capture_region=capture_region,
        ):
            if is_dark(captured.image, settings.dark_frame_threshold):
                continue

            room_type, confidence = classifier.predict(captured.image)
            transition = (
                False
                if previous_frame is None
                else is_transition(
                    previous_frame,
                    captured.image,
                    settings.transition_diff_threshold,
                )
            )
            direction = (
                None
                if previous_frame is None or not transition
                else estimate_direction(previous_frame, captured.image)
            )
            builder.observe(room_type, transition=transition, direction=direction)
            print(
                f"{captured.timestamp_ms}: {room_type.value} "
                f"confidence={confidence:.3f} transition={transition}",
                flush=True,
            )
            render(builder.graph)
            previous_frame = captured.image
            if interval_s:
                time.sleep(interval_s)
    except KeyboardInterrupt:
        print("Live pipeline stopped by user.", flush=True)


def _resolve_capture_region(settings: PipelineSettings) -> CaptureRegion | None:
    if not settings.window_process:
        return None
    found = find_window_for_process(settings.window_process)
    if found is None:
        print(
            f"WARNING: no visible {settings.window_process!r} window found; "
            "falling back to configured monitor.",
            flush=True,
        )
        return None
    hwnd, region = found
    try_focus_window(hwnd)
    time.sleep(0.5)
    return region
