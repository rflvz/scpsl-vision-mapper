"""Tests for dataset/cleaning.is_blurry and cleaning.is_dark — DNT-481.

Uses synthetic numpy arrays; no game server or live capture needed.
"""

from __future__ import annotations

import numpy as np

from scpsl_vision.dataset.cleaning import is_blurry, is_dark

# ---------------------------------------------------------------------------
# Synthetic image helpers
# ---------------------------------------------------------------------------


def solid_color_bgr(value: int = 128, h: int = 64, w: int = 64) -> object:
    """Return a solid-color BGR image (Laplacian variance ≈ 0 → blurry)."""
    img = np.full((h, w, 3), value, dtype=np.uint8)
    return img


def random_noise_bgr(h: int = 64, w: int = 64, seed: int = 42) -> object:
    """Return a random-noise BGR image (high Laplacian variance → not blurry)."""
    rng = np.random.default_rng(seed)
    return rng.integers(0, 256, (h, w, 3), dtype=np.uint8)


def dark_bgr(h: int = 64, w: int = 64) -> object:
    """Return an all-zero (pitch-black) BGR image."""
    return np.zeros((h, w, 3), dtype=np.uint8)


def bright_bgr(value: int = 200, h: int = 64, w: int = 64) -> object:
    """Return a uniformly bright BGR image."""
    return np.full((h, w, 3), value, dtype=np.uint8)


# ---------------------------------------------------------------------------
# T-006 tests — is_blurry (RED phase)
# ---------------------------------------------------------------------------


def test_solid_color_is_blurry() -> None:
    """A solid-color image has Laplacian variance ≈ 0 and must be flagged blurry."""
    assert is_blurry(solid_color_bgr(), threshold=100.0) is True


def test_random_noise_is_not_blurry() -> None:
    """A random-noise image has high variance and must NOT be flagged blurry."""
    assert is_blurry(random_noise_bgr(), threshold=100.0) is False


def test_threshold_is_exclusive_var_equal_to_threshold_is_not_blurry() -> None:
    """Threshold boundary is strictly-less-than: var == threshold → not blurry (False)."""
    # Use a solid image (var ≈ 0) with a threshold of exactly 0.0 — not blurry.
    # We need an image whose Laplacian var is exactly at threshold.
    # Use a solid image (var = 0) and a threshold of 0.0: 0 < 0.0 is False.
    assert is_blurry(solid_color_bgr(128), threshold=0.0) is False


def test_is_blurry_below_threshold_returns_true() -> None:
    """A solid image with var ≈ 0 is blurry for any threshold above 0."""
    assert is_blurry(solid_color_bgr(), threshold=50.0) is True


# ---------------------------------------------------------------------------
# T-006 tests — is_dark (RED phase)
# ---------------------------------------------------------------------------


def test_zero_array_is_dark() -> None:
    """An all-zero (black) image is dark (mean = 0 < 10.0 threshold)."""
    assert is_dark(dark_bgr(), threshold=10.0) is True


def test_bright_image_is_not_dark() -> None:
    """A bright image (mean intensity = 200) is NOT dark."""
    assert is_dark(bright_bgr(200), threshold=10.0) is False


def test_is_dark_exactly_on_threshold_is_not_dark() -> None:
    """Mean == threshold is not dark (strictly less than)."""
    # Create an image with exactly mean=10 in grayscale.
    # A uniform BGR image with value=10 → grayscale mean = 10.
    img = np.full((64, 64, 3), 10, dtype=np.uint8)
    assert is_dark(img, threshold=10.0) is False


def test_is_dark_just_below_threshold_is_dark() -> None:
    """Mean just below threshold (9) flags as dark."""
    img = np.full((64, 64, 3), 9, dtype=np.uint8)
    assert is_dark(img, threshold=10.0) is True
