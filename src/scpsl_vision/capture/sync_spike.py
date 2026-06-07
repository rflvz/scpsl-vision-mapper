"""Sync-validation spike — DNT-480, T-021.

The gate before any dataset collection. It measures, per frame, the absolute
distance to its nearest server tick (``|frame_ts - matched_tick_ts|``) and
reports p50/p99 of those deltas. If p99 is below the configured threshold
(default 80ms), label quality is good enough to start collecting.

This module is PURE measurement logic — it consumes already-captured frames and
already-parsed ticks, so it is fully unit-testable without a screen or a server.
Capturing the data and rendering live plots are the entrypoint's job.
"""

from __future__ import annotations

import bisect
from collections.abc import Iterable, Sequence
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class SyncReport:
    """Result of a sync-validation spike run."""

    frame_count: int  # frames considered
    matched_count: int  # frames that had at least one tick to measure against
    deltas_ms: tuple[int, ...]  # nearest-tick delta per matched frame
    p50_ms: float
    p99_ms: float
    threshold_ms: int
    passed: bool  # True iff matched_count > 0 AND p99 < threshold


def nearest_delta_ms(frame_ts: int, sorted_timestamps: Sequence[int]) -> int | None:
    """Absolute ms from a frame to the nearest tick timestamp.

    Unlike the synchronizer, this is NOT a tolerance filter: it returns the true
    nearest delta even when it is large, because that is precisely what the spike
    must surface (clock skew, capture stalls). Returns ``None`` when there are no
    ticks at all.
    """
    if not sorted_timestamps:
        return None

    idx = bisect.bisect_left(sorted_timestamps, frame_ts)
    best: int | None = None
    for j in (idx - 1, idx):
        if 0 <= j < len(sorted_timestamps):
            delta = abs(sorted_timestamps[j] - frame_ts)
            if best is None or delta < best:
                best = delta
    return best


def percentile(values: Sequence[float], q: float) -> float:
    """Linear-interpolated percentile ``q`` (0-100) of ``values``."""
    if not values:
        raise ValueError("percentile of an empty sequence is undefined")
    return float(np.percentile(np.asarray(values, dtype=float), q))


def evaluate_sync(
    frame_timestamps: Iterable[int],
    tick_timestamps: Iterable[int],
    threshold_ms: int = 80,
) -> SyncReport:
    """Measure frame/tick alignment and decide whether the gate passes.

    Operates on raw millisecond timestamps — clock alignment does not depend on
    room type, so tick timestamps should come from
    :func:`scpsl_vision.capture.log_reader.read_tick_timestamps` (all rooms),
    not the scope-filtered ``read_log``.

    The gate passes only when there is data to judge (at least one frame matched
    a tick) AND the p99 nearest-tick delta is strictly below ``threshold_ms``.
    """
    sorted_ts = sorted(tick_timestamps)

    deltas: list[int] = []
    frame_count = 0
    for frame_ts in frame_timestamps:
        frame_count += 1
        delta = nearest_delta_ms(frame_ts, sorted_ts)
        if delta is not None:
            deltas.append(delta)

    matched_count = len(deltas)
    if matched_count == 0:
        return SyncReport(
            frame_count=frame_count,
            matched_count=0,
            deltas_ms=(),
            p50_ms=0.0,
            p99_ms=0.0,
            threshold_ms=threshold_ms,
            passed=False,
        )

    p50 = percentile(deltas, 50)
    p99 = percentile(deltas, 99)
    return SyncReport(
        frame_count=frame_count,
        matched_count=matched_count,
        deltas_ms=tuple(deltas),
        p50_ms=p50,
        p99_ms=p99,
        threshold_ms=threshold_ms,
        passed=p99 < threshold_ms,
    )


def format_histogram(deltas: Sequence[int], bins: int = 10, width: int = 40) -> str:
    """Render a plain-text histogram of deltas for the CLI spike report.

    Kept here (not in the script) so the entrypoint stays logic-free and this
    presentation logic remains testable. A text histogram avoids pulling in
    matplotlib for what is a one-shot terminal check.
    """
    if not deltas:
        return "(no deltas to plot)"

    lo, hi = min(deltas), max(deltas)
    if hi == lo:
        return f"all {len(deltas)} deltas == {lo} ms"

    edges = np.linspace(lo, hi, bins + 1)
    counts, _ = np.histogram(deltas, bins=edges)
    peak = int(counts.max()) or 1

    lines = []
    for i, count in enumerate(counts):
        bar = "#" * int(round(width * int(count) / peak))
        label = f"{edges[i]:6.0f}-{edges[i + 1]:<6.0f} ms"
        lines.append(f"{label} | {bar} {int(count)}")
    return "\n".join(lines)
