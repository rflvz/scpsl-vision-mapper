"""Tests for Windows capture-bound helpers."""

from __future__ import annotations

from scpsl_vision.capture.window_bounds import looks_dpi_scaled


def test_looks_dpi_scaled_detects_qhd_at_150_percent() -> None:
    assert looks_dpi_scaled(width=1707, height=960, expected_width=2560, expected_height=1440)


def test_looks_dpi_scaled_rejects_native_qhd() -> None:
    assert not looks_dpi_scaled(width=2560, height=1440, expected_width=2560, expected_height=1440)


def test_looks_dpi_scaled_rejects_unrelated_rectangles() -> None:
    assert not looks_dpi_scaled(width=1200, height=900, expected_width=2560, expected_height=1440)
