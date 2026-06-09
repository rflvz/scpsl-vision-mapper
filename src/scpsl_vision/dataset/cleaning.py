"""Automatic dataset cleaning.

DNT-481. Two filters, integrated into the capture-to-dataset flow:

1. Drop dark frames — low mean grayscale intensity (SCP-079 blackout guard).
2. Drop blurry frames — low Laplacian variance means excessive motion.
3. Drop transition frames between rooms — they are ambiguous.

Thresholds are calibrated via config (``DatasetSettings``), never hardcoded.
"""

from __future__ import annotations

import cv2
import numpy as np


def laplacian_variance(image: object) -> float:
    """Return the grayscale Laplacian variance used as the low-detail score."""
    arr = np.asarray(image)
    gray = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
    return float(cv2.Laplacian(gray, cv2.CV_64F).var())


def is_blurry(image: object, threshold: float) -> bool:
    """Return ``True`` if the frame's Laplacian variance is *strictly below* ``threshold``.

    A solid-color or severely motion-blurred frame has near-zero Laplacian
    variance; a frame with detail has a high variance.  The threshold boundary
    is exclusive: ``var == threshold`` is **not** considered blurry.

    Args:
        image: BGR numpy array (H, W, 3) uint8.
        threshold: Laplacian variance below which the frame is discarded.
            Sourced from ``DatasetSettings.blur_laplacian_threshold``.
    """
    return laplacian_variance(image) < threshold


def is_dark(image: object, threshold: float) -> bool:
    """Return ``True`` if the frame's mean grayscale intensity is *strictly below* ``threshold``.

    Detects SCP-079 blackout frames where the screen is near-black and no
    useful visual features are present.  The threshold boundary is exclusive:
    ``mean == threshold`` is **not** considered dark.

    Args:
        image: BGR numpy array (H, W, 3) uint8.
        threshold: Mean grayscale intensity below which the frame is discarded.
            Sourced from ``DatasetSettings.dark_frame_threshold``.
    """
    arr = np.asarray(image)
    gray = cv2.cvtColor(arr, cv2.COLOR_BGR2GRAY)
    mean: float = float(np.mean(gray))
    return mean < threshold
