"""Tests for capture/sync_spike — DNT-480, T-021.

The sync-validation spike is the gate before any dataset collection: it measures
``|frame_ts - matched_tick_ts|`` across a capture session and asserts the p99
delta is below the configured threshold. It operates on raw timestamps (ms) —
clock alignment is independent of room type — so these tests use plain int
sequences; no live server, no mss, no game.
"""

from __future__ import annotations

import pytest

from scpsl_vision.capture.sync_spike import (
    SyncReport,
    evaluate_sync,
    format_histogram,
    nearest_delta_ms,
    percentile,
)

# ---------------------------------------------------------------------------
# nearest_delta_ms
# ---------------------------------------------------------------------------


def test_nearest_delta_picks_closest_neighbour() -> None:
    ticks = [100, 200, 300]
    assert nearest_delta_ms(180, ticks) == 20  # closer to 200 than 100


def test_nearest_delta_exact_match_is_zero() -> None:
    assert nearest_delta_ms(200, [100, 200, 300]) == 0


def test_nearest_delta_before_first_tick() -> None:
    assert nearest_delta_ms(50, [100, 200]) == 50


def test_nearest_delta_after_last_tick() -> None:
    assert nearest_delta_ms(500, [100, 200]) == 300


def test_nearest_delta_empty_ticks_is_none() -> None:
    assert nearest_delta_ms(123, []) is None


def test_nearest_delta_measures_beyond_tolerance() -> None:
    # The spike must report the TRUE nearest delta even if it is large; it is
    # not a tolerance filter — that is the point of validating clock alignment.
    assert nearest_delta_ms(1000, [100]) == 900


# ---------------------------------------------------------------------------
# percentile
# ---------------------------------------------------------------------------


def test_percentile_p50_of_uniform() -> None:
    assert percentile([10, 20, 30, 40, 50], 50) == 30


def test_percentile_p99_near_max() -> None:
    values = list(range(101))  # 0..100
    assert percentile(values, 99) == pytest.approx(99.0)


def test_percentile_empty_raises() -> None:
    with pytest.raises(ValueError):
        percentile([], 99)


# ---------------------------------------------------------------------------
# evaluate_sync — the gate (operates on raw timestamps)
# ---------------------------------------------------------------------------


def test_evaluate_sync_passes_when_p99_below_threshold() -> None:
    # Frames land within ~30ms of 100ms-spaced ticks → p99 well under 80ms.
    tick_ts = list(range(0, 1000, 100))
    frame_ts = [t + 30 for t in range(0, 900, 100)]
    report = evaluate_sync(frame_ts, tick_ts, threshold_ms=80)
    assert report.passed is True
    assert report.p99_ms < 80
    assert report.frame_count == len(frame_ts)
    assert report.matched_count == len(frame_ts)


def test_evaluate_sync_fails_when_p99_at_or_above_threshold() -> None:
    # Ticks 200ms apart, frames landing dead-centre → nearest delta 100ms,
    # above the 80ms gate even after accounting for the nearest neighbour.
    tick_ts = list(range(0, 1000, 200))
    frame_ts = [t + 100 for t in range(0, 800, 200)]
    report = evaluate_sync(frame_ts, tick_ts, threshold_ms=80)
    assert report.passed is False
    assert report.p99_ms >= 80


def test_evaluate_sync_empty_ticks_does_not_pass() -> None:
    report = evaluate_sync([10], [], threshold_ms=80)
    assert report.passed is False
    assert report.matched_count == 0


def test_evaluate_sync_no_frames_does_not_pass() -> None:
    report = evaluate_sync([], [0], threshold_ms=80)
    assert report.passed is False
    assert report.frame_count == 0


def test_evaluate_sync_returns_sync_report() -> None:
    report = evaluate_sync([5], [0], threshold_ms=80)
    assert isinstance(report, SyncReport)
    assert report.threshold_ms == 80


# ---------------------------------------------------------------------------
# format_histogram
# ---------------------------------------------------------------------------


def test_format_histogram_returns_string_with_counts() -> None:
    out = format_histogram([0, 0, 50, 99], bins=2)
    assert isinstance(out, str)
    assert out  # non-empty


def test_format_histogram_empty_is_handled() -> None:
    out = format_histogram([], bins=5)
    assert isinstance(out, str)
