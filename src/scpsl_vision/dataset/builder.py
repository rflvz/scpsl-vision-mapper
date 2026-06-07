"""Write labeled frames into torchvision ``ImageFolder`` layout.

DNT-482. One directory per class:

    data/dataset/LczStraight/frame_00001.jpg
    data/dataset/LczCurve/...
    data/dataset/Lcz914/...
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from pathlib import Path

import cv2
import numpy as np

from scpsl_vision.capture.synchronizer import LabeledFrame
from scpsl_vision.config.settings import DatasetSettings
from scpsl_vision.dataset.cleaning import is_blurry, is_dark


@dataclass(frozen=True)
class CleaningStats:
    """Summary of frames processed and filtered by ``build_dataset``."""

    total: int
    dark_dropped: int
    blurry_dropped: int
    transition_dropped: int
    written: int


def build_dataset(
    frames: Iterable[LabeledFrame],
    dataset_dir: Path,
    settings: DatasetSettings,
) -> CleaningStats:
    """Persist labeled frames into per-class folders, applying cleaning filters.

    Filter order (cheapest first, label-validity dominates):
        1. Transition frame drop (``is_transition``) — free boolean read; label is invalid
           regardless of image quality, so it must be checked before any image-quality filter
        2. Dark-frame guard (``is_dark``) — cheap mean-intensity check
        3. Blur filter (``is_blurry``) — expensive Laplacian variance (last)

    Returns a ``CleaningStats`` with per-category drop counts and total written.

    Args:
        frames: Stream of ``LabeledFrame`` objects from the synchronizer.
        dataset_dir: Root directory for the ImageFolder layout.
        settings: Cleaning thresholds and dataset configuration.
    """
    total = 0
    dark_dropped = 0
    blurry_dropped = 0
    transition_dropped = 0
    written = 0

    # Per-class sequential counters (1-based, zero-padded to 5 digits).
    # Seed from disk so multiple capture batches append instead of overwriting
    # frame_00001.jpg on every call.
    class_counters: dict[str, int] = defaultdict(int)
    for class_dir in dataset_dir.iterdir() if dataset_dir.exists() else ():
        if class_dir.is_dir():
            class_counters[class_dir.name] = _highest_existing_frame_index(class_dir)

    for labeled in frames:
        total += 1
        image = labeled.frame.image

        # --- Filter 1: Transition frame drop (free boolean — label invalid regardless) ---
        if settings.drop_transition_frames and labeled.is_transition:
            transition_dropped += 1
            continue

        # --- Filter 2: Dark-frame guard (cheap — mean intensity) ---
        if is_dark(image, settings.dark_frame_threshold):
            dark_dropped += 1
            continue

        # --- Filter 3: Blur filter (expensive — Laplacian variance, last) ---
        if is_blurry(image, settings.blur_laplacian_threshold):
            blurry_dropped += 1
            continue

        # --- Write surviving frame ---
        class_name = labeled.room_type.value
        class_dir = dataset_dir / class_name
        class_dir.mkdir(parents=True, exist_ok=True)

        class_counters[class_name] += 1
        counter = class_counters[class_name]
        filename = f"frame_{counter:05d}.jpg"
        out_path = class_dir / filename

        arr = np.asarray(image)
        cv2.imwrite(str(out_path), arr)
        written += 1

    return CleaningStats(
        total=total,
        dark_dropped=dark_dropped,
        blurry_dropped=blurry_dropped,
        transition_dropped=transition_dropped,
        written=written,
    )


def _highest_existing_frame_index(class_dir: Path) -> int:
    """Return the highest ``frame_NNNNN.jpg`` index already present in a class dir."""
    highest = 0
    for path in class_dir.glob("frame_*.jpg"):
        stem = path.stem
        _, _, suffix = stem.partition("_")
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return highest
