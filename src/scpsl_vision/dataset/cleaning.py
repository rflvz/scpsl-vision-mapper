"""Automatic dataset cleaning.

DNT-481. Two filters, integrated into the capture-to-dataset flow:

1. Drop blurry frames — low Laplacian variance means excessive motion.
2. Drop transition frames between rooms — they are ambiguous.

Thresholds are calibrated via config (``DatasetSettings``), never hardcoded.
"""

from __future__ import annotations


def is_blurry(image: object, threshold: float) -> bool:
    """Return True if the frame's Laplacian variance is below ``threshold``.

    TODO(DNT-481): implement with cv2.Laplacian variance.
    """
    raise NotImplementedError("DNT-481: implement Laplacian-variance blur check")
