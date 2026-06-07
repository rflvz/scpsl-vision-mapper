"""Capture orchestration for sync spikes and dataset collection.

This module keeps ``scripts/capture.py`` as a thin CLI: argument parsing lives
there, while testable orchestration lives here.
"""

from __future__ import annotations

import threading
import time

from scpsl_vision.capture.log_reader import read_log, read_tick_timestamps
from scpsl_vision.capture.screen_grabber import CapturedFrame, CaptureRegion, grab_frames
from scpsl_vision.capture.sync_spike import evaluate_sync, format_histogram
from scpsl_vision.capture.synchronizer import synchronize
from scpsl_vision.capture.window_capture import find_window_for_process, try_focus_window
from scpsl_vision.config.settings import CaptureSettings, DatasetSettings
from scpsl_vision.dataset.builder import CleaningStats, build_dataset
from scpsl_vision.dataset.stats import validate_balance


def run_spike(
    settings: CaptureSettings,
    duration_s: int,
    fps: int,
    window_process: str | None,
) -> int:
    """Capture for ``duration_s`` seconds, evaluate sync, return an exit code."""
    if not settings.log_path.exists():
        print(f"ERROR: server log not found: {settings.log_path}", flush=True)
        print("Is the plugin running and writing here? Check 'log_path' in", flush=True)
        print("configs/capture.yaml against the plugin's LogPath.", flush=True)
        return 2

    interval_s = 1.0 / fps if fps > 0 else 0.0
    capture_region = _resolve_capture_region(settings, window_process)

    print("Sync-validation spike (T-021) — starting", flush=True)
    print(f"  monitor index   : {settings.monitor_index}", flush=True)
    if capture_region is not None:
        print(
            "  capture region  : "
            f"{capture_region.left},{capture_region.top} "
            f"{capture_region.width}x{capture_region.height}",
            flush=True,
        )
    print(f"  log file        : {settings.log_path}", flush=True)
    print(f"  duration        : {duration_s}s   target ~{fps} fps", flush=True)
    print(f"  gate threshold  : p99 < {settings.spike_p99_threshold_ms} ms", flush=True)
    print("  walk through LCZ now...\n", flush=True)

    stop = threading.Event()
    timer = threading.Timer(duration_s, stop.set)
    timer.start()

    frame_timestamps: list[int] = []
    start = time.monotonic()
    last_report = start
    try:
        for frame in grab_frames(
            monitor_index=settings.monitor_index,
            stop_event=stop,
            capture_region=capture_region,
        ):
            frame_timestamps.append(frame.timestamp_ms)
            now = time.monotonic()
            if now - last_report >= 1.0:
                print(
                    f"  ...capturing: {len(frame_timestamps)} frames, "
                    f"{now - start:.0f}/{duration_s}s",
                    flush=True,
                )
                last_report = now
            if interval_s:
                time.sleep(interval_s)
    finally:
        timer.cancel()

    print(f"\nCapture finished: {len(frame_timestamps)} frames. Reading server log...", flush=True)
    tick_timestamps = list(read_tick_timestamps(str(settings.log_path)))
    print(f"Log ticks parsed: {len(tick_timestamps)}", flush=True)
    report = evaluate_sync(
        frame_timestamps, tick_timestamps, threshold_ms=settings.spike_p99_threshold_ms
    )

    print(f"\nSync-validation spike (T-021) — {duration_s}s window")
    print(f"  frames captured : {report.frame_count}")
    print(f"  frames matched  : {report.matched_count}")
    print(f"  p50 delta       : {report.p50_ms:.1f} ms")
    print(f"  p99 delta       : {report.p99_ms:.1f} ms")
    print(f"  gate threshold  : p99 < {report.threshold_ms} ms")
    print("\nDelta histogram (|frame_ts - nearest_tick_ts|):")
    print(format_histogram(list(report.deltas_ms)))

    if report.passed:
        print("\nGATE PASSED — sync is good enough to start collecting (T-022).")
        return 0

    print("\nGATE FAILED — do NOT collect yet.")
    if report.p50_ms < report.threshold_ms:
        print(
            f"  p50 is fine ({report.p50_ms:.0f} ms) but p99 is {report.p99_ms:.0f} ms — "
            "likely a tick GAP in the window"
        )
        print("  (round restart or empty server). Re-run inside ONE continuous round,")
        print("  staying in-game the whole time. Do not span a restart.")
    else:
        print(
            f"  p50 itself is high ({report.p50_ms:.0f} ms) — genuine clock skew. "
            "Check both clocks"
        )
        print("  use the same source and/or reduce TickIntervalMs in the plugin.")
    return 1


def run_collection(
    settings: CaptureSettings,
    dataset_settings: DatasetSettings,
    duration_s: int,
    fps: int,
    batch_seconds: int,
    window_process: str | None,
) -> int:
    """Capture, synchronize, clean, and write an ImageFolder dataset."""
    if not settings.log_path.exists():
        print(f"ERROR: server log not found: {settings.log_path}", flush=True)
        return 2

    interval_s = 1.0 / fps if fps > 0 else 0.0
    capture_region = _resolve_capture_region(settings, window_process)
    dataset_settings.dataset_dir.mkdir(parents=True, exist_ok=True)

    print("Dataset collection (T-022) — starting", flush=True)
    print(f"  dataset dir     : {dataset_settings.dataset_dir}", flush=True)
    print(f"  log file        : {settings.log_path}", flush=True)
    print(f"  duration        : {duration_s}s   target ~{fps} fps", flush=True)
    print(f"  sync tolerance  : ±{settings.sync_tolerance_ms} ms", flush=True)
    print(f"  batch window    : {batch_seconds}s", flush=True)

    stop = threading.Event()
    timer = threading.Timer(duration_s, stop.set)
    timer.start()

    total_stats = _empty_stats()
    batch: list[CapturedFrame] = []
    start = time.monotonic()
    last_flush = start

    try:
        for frame in grab_frames(
            monitor_index=settings.monitor_index,
            stop_event=stop,
            capture_region=capture_region,
        ):
            batch.append(frame)
            now = time.monotonic()
            if now - last_flush >= batch_seconds:
                stats = _process_batch(batch, settings, dataset_settings)
                total_stats = _merge_stats(total_stats, stats)
                print(
                    "  batch: "
                    f"frames={stats.total}, written={stats.written}, "
                    f"dark={stats.dark_dropped}, blurry={stats.blurry_dropped}, "
                    f"transition={stats.transition_dropped}",
                    flush=True,
                )
                batch = []
                last_flush = now
            if interval_s:
                time.sleep(interval_s)
    finally:
        timer.cancel()

    if batch:
        stats = _process_batch(batch, settings, dataset_settings)
        total_stats = _merge_stats(total_stats, stats)

    print("\nDataset collection summary:")
    print(f"  frames matched/processed : {total_stats.total}")
    print(f"  frames written           : {total_stats.written}")
    print(f"  dark dropped             : {total_stats.dark_dropped}")
    print(f"  blurry dropped           : {total_stats.blurry_dropped}")
    print(f"  transition dropped       : {total_stats.transition_dropped}")

    counts = validate_balance(dataset_settings.dataset_dir, dataset_settings.min_frames_per_class)
    print("\nPer-class counts:")
    for class_name, count in sorted(counts.items()):
        print(f"  {class_name}: {count}")

    return 0 if total_stats.written > 0 else 1


def _resolve_capture_region(
    settings: CaptureSettings,
    window_process: str | None,
) -> CaptureRegion | None:
    capture_region = settings.capture_region
    if not window_process:
        return capture_region

    found = find_window_for_process(window_process)
    if found is None:
        print(
            f"WARNING: no visible {window_process!r} window found; "
            "falling back to configured monitor/region.",
            flush=True,
        )
        return capture_region

    hwnd, capture_region = found
    try_focus_window(hwnd)
    time.sleep(0.5)
    print(
        "Using window bounds: "
        f"left={capture_region.left}, top={capture_region.top}, "
        f"width={capture_region.width}, height={capture_region.height}",
        flush=True,
    )
    return capture_region


def _process_batch(
    batch: list[CapturedFrame],
    settings: CaptureSettings,
    dataset_settings: DatasetSettings,
) -> CleaningStats:
    ticks = list(read_log(str(settings.log_path)))
    labeled = synchronize(
        batch,
        ticks,
        tolerance_ms=settings.sync_tolerance_ms,
    )
    return build_dataset(labeled, dataset_settings.dataset_dir, dataset_settings)


def _merge_stats(left: CleaningStats, right: CleaningStats) -> CleaningStats:
    return CleaningStats(
        total=left.total + right.total,
        dark_dropped=left.dark_dropped + right.dark_dropped,
        blurry_dropped=left.blurry_dropped + right.blurry_dropped,
        transition_dropped=left.transition_dropped + right.transition_dropped,
        written=left.written + right.written,
    )


def _empty_stats() -> CleaningStats:
    return CleaningStats(
        total=0,
        dark_dropped=0,
        blurry_dropped=0,
        transition_dropped=0,
        written=0,
    )
