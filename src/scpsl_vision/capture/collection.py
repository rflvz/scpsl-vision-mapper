"""Capture orchestration for sync spikes and dataset collection.

This module keeps ``scripts/capture.py`` as a thin CLI: argument parsing lives
there, while testable orchestration lives here.
"""

from __future__ import annotations

import threading
import time
from collections.abc import Iterator
from pathlib import Path

from scpsl_vision.capture.log_reader import read_log, read_tick_timestamps
from scpsl_vision.capture.screen_grabber import (
    CapturedFrame,
    CaptureRegion,
    grab_frames,
    grab_window_frames,
)
from scpsl_vision.capture.sync_spike import evaluate_sync, format_histogram
from scpsl_vision.capture.synchronizer import synchronize
from scpsl_vision.capture.window_capture import (
    find_window_for_process,
    try_focus_window,
)
from scpsl_vision.config.settings import CaptureSettings, DatasetSettings
from scpsl_vision.dataset.builder import CleaningStats, build_dataset
from scpsl_vision.dataset.stats import class_counts, validate_balance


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
    capture_region = None if settings.capture_backend == "wgc" else _resolve_capture_region(
        settings, window_process
    )
    window_hwnd = _resolve_wgc_window_hwnd(settings, window_process)

    print("Sync-validation spike (T-021) - starting", flush=True)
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
        for frame in _grab_configured_frames(settings, stop, capture_region, window_hwnd):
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

    print(f"\nSync-validation spike (T-021) - {duration_s}s window")
    print(f"  frames captured : {report.frame_count}")
    print(f"  frames matched  : {report.matched_count}")
    print(f"  p50 delta       : {report.p50_ms:.1f} ms")
    print(f"  p99 delta       : {report.p99_ms:.1f} ms")
    print(f"  gate threshold  : p99 < {report.threshold_ms} ms")
    print("\nDelta histogram (|frame_ts - nearest_tick_ts|):")
    print(format_histogram(list(report.deltas_ms)))

    if report.passed:
        print("\nGATE PASSED - sync is good enough to start collecting (T-022).")
        return 0

    print("\nGATE FAILED - do NOT collect yet.")
    if report.p50_ms < report.threshold_ms:
        print(
            f"  p50 is fine ({report.p50_ms:.0f} ms) but p99 is {report.p99_ms:.0f} ms - "
            "likely a tick GAP in the window"
        )
        print("  (round restart or empty server). Re-run inside ONE continuous round,")
        print("  staying in-game the whole time. Do not span a restart.")
    else:
        print(
            f"  p50 itself is high ({report.p50_ms:.0f} ms) - genuine clock skew. "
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
    *,
    until_complete: bool = False,
) -> int:
    """Capture, synchronize, clean, and write an ImageFolder dataset."""
    if not settings.log_path.exists():
        print(f"ERROR: server log not found: {settings.log_path}", flush=True)
        return 2

    interval_s = 1.0 / fps if fps > 0 else 0.0
    capture_region = None if settings.capture_backend == "wgc" else _resolve_capture_region(
        settings, window_process
    )
    window_hwnd = _resolve_wgc_window_hwnd(settings, window_process)
    dataset_settings.dataset_dir.mkdir(parents=True, exist_ok=True)

    print("Dataset collection (T-022) - starting", flush=True)
    print(f"  dataset dir     : {dataset_settings.dataset_dir}", flush=True)
    print(f"  noisy dataset   : {dataset_settings.noisy_dataset_dir}", flush=True)
    print(f"  log file        : {settings.log_path}", flush=True)
    duration_label = "until dataset complete" if until_complete else f"{duration_s}s"
    print(f"  duration        : {duration_label}   target ~{fps} fps", flush=True)
    print(f"  sync tolerance  : +/-{settings.sync_tolerance_ms} ms", flush=True)
    print(f"  batch window    : {batch_seconds}s", flush=True)
    if until_complete:
        print(
            f"  completion      : every clean class >= "
            f"{dataset_settings.min_frames_per_class} frames",
            flush=True,
        )

    if until_complete and dataset_is_complete(
        dataset_settings.dataset_dir,
        dataset_settings.min_frames_per_class,
    ):
        print("Dataset already complete; nothing to capture.", flush=True)
        return 0

    stop = threading.Event()
    timer: threading.Timer | None = None
    if not until_complete:
        timer = threading.Timer(duration_s, stop.set)
        timer.start()

    total_stats = _empty_stats()
    batch: list[CapturedFrame] = []
    start = time.monotonic()
    last_flush = start

    try:
        for frame in _grab_configured_frames(settings, stop, capture_region, window_hwnd):
            batch.append(frame)
            now = time.monotonic()
            if now - last_flush >= batch_seconds:
                stats = _process_batch(batch, settings, dataset_settings)
                total_stats = _merge_stats(total_stats, stats)
                print(_format_batch_stats(stats), flush=True)
                if until_complete and dataset_is_complete(
                    dataset_settings.dataset_dir,
                    dataset_settings.min_frames_per_class,
                ):
                    print("Dataset complete; stopping capture.", flush=True)
                    stop.set()
                batch = []
                last_flush = now
            if interval_s:
                time.sleep(interval_s)
    finally:
        if timer is not None:
            timer.cancel()

    if batch:
        stats = _process_batch(batch, settings, dataset_settings)
        total_stats = _merge_stats(total_stats, stats)
        print(_format_batch_stats(stats), flush=True)

    print("\nDataset collection summary:")
    print(f"  frames matched/processed : {total_stats.total}")
    print(f"  frames written           : {total_stats.written}")
    print(f"  noisy frames written     : {total_stats.noisy_written}")
    print(f"  dark dropped             : {total_stats.dark_dropped}")
    print(f"  blurry dropped           : {total_stats.blurry_dropped}")
    print(f"  transition dropped       : {total_stats.transition_dropped}")

    counts = validate_balance(dataset_settings.dataset_dir, dataset_settings.min_frames_per_class)
    print("\nPer-class clean counts:")
    for class_name, count in sorted(counts.items()):
        print(f"  {class_name}: {count}")

    return 0 if total_stats.written + total_stats.noisy_written > 0 else 1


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


def _resolve_wgc_window_hwnd(
    settings: CaptureSettings,
    window_process: str | None,
) -> int | None:
    if settings.capture_backend != "wgc":
        return None
    if not window_process:
        raise ValueError("capture_backend='wgc' requires --window-process")
    found = find_window_for_process(window_process)
    if found is None:
        raise RuntimeError(f"no visible {window_process!r} window found for WGC capture")
    hwnd, region = found
    print(
        "Using Windows Graphics Capture HWND: "
        f"{hwnd} ({region.width}x{region.height})",
        flush=True,
    )
    return hwnd


def _grab_configured_frames(
    settings: CaptureSettings,
    stop: threading.Event,
    capture_region: CaptureRegion | None,
    window_hwnd: int | None,
) -> Iterator[CapturedFrame]:
    if settings.capture_backend == "mss":
        return grab_frames(
            monitor_index=settings.monitor_index,
            stop_event=stop,
            capture_region=capture_region,
        )
    if settings.capture_backend == "wgc":
        if window_hwnd is None:
            raise ValueError("WGC capture requires a resolved HWND")
        return grab_window_frames(window_hwnd, stop_event=stop)
    raise ValueError(f"unknown capture_backend: {settings.capture_backend!r}")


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
        noisy_written=left.noisy_written + right.noisy_written,
        written=left.written + right.written,
        matched_by_class=_merge_counts(left.matched_by_class, right.matched_by_class),
        clean_by_class=_merge_counts(left.clean_by_class, right.clean_by_class),
        noisy_by_class=_merge_counts(left.noisy_by_class, right.noisy_by_class),
        unusable_by_class=_merge_counts(left.unusable_by_class, right.unusable_by_class),
        detail_count=left.detail_count + right.detail_count,
        detail_sum=left.detail_sum + right.detail_sum,
        detail_min=_min_optional(left.detail_min, right.detail_min),
        detail_max=_max_optional(left.detail_max, right.detail_max),
    )


def _empty_stats() -> CleaningStats:
    return CleaningStats(
        total=0,
        dark_dropped=0,
        blurry_dropped=0,
        transition_dropped=0,
        noisy_written=0,
        written=0,
    )


def dataset_is_complete(dataset_dir: Path, min_frames_per_class: int) -> bool:
    """Return true when every modeled class has enough clean frames."""
    counts = class_counts(dataset_dir)
    return all(count >= min_frames_per_class for count in counts.values())


def _format_batch_stats(stats: CleaningStats) -> str:
    return (
        "  batch: "
        f"frames={stats.total}, written={stats.written}, "
        f"noisy={stats.noisy_written}, "
        f"dark={stats.dark_dropped}, blurry={stats.blurry_dropped}, "
        f"transition={stats.transition_dropped}"
        f"{_format_detail_stats(stats)}"
        f"{_format_class_routes(stats)}"
    )


def _format_detail_stats(stats: CleaningStats) -> str:
    if stats.detail_count == 0 or stats.detail_min is None or stats.detail_max is None:
        return ""
    mean = stats.detail_sum / stats.detail_count
    return f", laplacian=min:{stats.detail_min:.1f}/avg:{mean:.1f}/max:{stats.detail_max:.1f}"


def _format_class_routes(stats: CleaningStats) -> str:
    routes: list[str] = []
    for class_name in sorted(stats.matched_by_class):
        parts = [f"{class_name}:matched={stats.matched_by_class[class_name]}"]
        clean = stats.clean_by_class.get(class_name, 0)
        noisy = stats.noisy_by_class.get(class_name, 0)
        unusable = stats.unusable_by_class.get(class_name, 0)
        if clean:
            parts.append(f"clean={clean}")
        if noisy:
            parts.append(f"noisy={noisy}")
        if unusable:
            parts.append(f"unusable={unusable}")
        routes.append("/".join(parts))
    return "" if not routes else " | labels: " + ", ".join(routes)


def _merge_counts(left: dict[str, int], right: dict[str, int]) -> dict[str, int]:
    merged = dict(left)
    for key, value in right.items():
        merged[key] = merged.get(key, 0) + value
    return merged


def _min_optional(left: float | None, right: float | None) -> float | None:
    if left is None:
        return right
    if right is None:
        return left
    return min(left, right)


def _max_optional(left: float | None, right: float | None) -> float | None:
    if left is None:
        return right
    if right is None:
        return left
    return max(left, right)
