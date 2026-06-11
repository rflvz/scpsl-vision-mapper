"""Write labeled frames into torchvision ``ImageFolder`` layouts.

DNT-482. Clean frames and noisy-but-usable frames are kept separately:

    data/dataset/LczStraight/frame_00001.jpg
    data/dataset_noisy/LczStraight/frame_00001.jpg

Both layouts remain valid ``ImageFolder`` datasets, so training can opt into
clean-only or clean+noisy data without changing labels.
"""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path

import cv2
import numpy as np

from scpsl_vision.capture.synchronizer import LabeledFrame
from scpsl_vision.config.settings import DatasetSettings
from scpsl_vision.dataset.cleaning import is_dark, laplacian_variance


@dataclass(frozen=True)
class CleaningStats:
    """Summary of frames processed and filtered by ``build_dataset``."""

    total: int
    dark_dropped: int
    blurry_dropped: int
    transition_dropped: int
    noisy_written: int
    written: int
    matched_by_class: dict[str, int] = field(default_factory=dict)
    clean_by_class: dict[str, int] = field(default_factory=dict)
    noisy_by_class: dict[str, int] = field(default_factory=dict)
    unusable_by_class: dict[str, int] = field(default_factory=dict)
    detail_count: int = 0
    detail_sum: float = 0.0
    detail_min: float | None = None
    detail_max: float | None = None


def build_dataset(
    frames: Iterable[LabeledFrame],
    dataset_dir: Path,
    settings: DatasetSettings,
) -> CleaningStats:
    """Persist labeled frames into clean/noisy per-class folders."""
    total = 0
    dark_dropped = 0
    blurry_dropped = 0
    transition_dropped = 0
    noisy_written = 0
    written = 0

    matched_by_class: dict[str, int] = defaultdict(int)
    clean_by_class: dict[str, int] = defaultdict(int)
    noisy_by_class: dict[str, int] = defaultdict(int)
    unusable_by_class: dict[str, int] = defaultdict(int)
    detail_count = 0
    detail_sum = 0.0
    detail_min: float | None = None
    detail_max: float | None = None

    clean_counters = _seed_class_counters(dataset_dir)
    noisy_dataset_dir = settings.noisy_dataset_dir
    noisy_counters = _seed_class_counters(noisy_dataset_dir)

    for labeled in frames:
        total += 1
        image = labeled.frame.image
        class_name = labeled.room_type.value
        matched_by_class[class_name] += 1

        if settings.drop_transition_frames and labeled.is_transition:
            transition_dropped += 1
            continue

        if is_dark(image, settings.dark_frame_threshold):
            dark_dropped += 1
            continue

        detail_score = laplacian_variance(image)
        detail_count += 1
        detail_sum += detail_score
        detail_min = detail_score if detail_min is None else min(detail_min, detail_score)
        detail_max = detail_score if detail_max is None else max(detail_max, detail_score)

        if detail_score < settings.noisy_laplacian_min_threshold:
            blurry_dropped += 1
            unusable_by_class[class_name] += 1
            continue

        if detail_score < settings.blur_laplacian_threshold:
            _write_labeled_frame(image, noisy_dataset_dir, class_name, noisy_counters)
            noisy_written += 1
            noisy_by_class[class_name] += 1
        else:
            _write_labeled_frame(image, dataset_dir, class_name, clean_counters)
            written += 1
            clean_by_class[class_name] += 1

    return CleaningStats(
        total=total,
        dark_dropped=dark_dropped,
        blurry_dropped=blurry_dropped,
        transition_dropped=transition_dropped,
        noisy_written=noisy_written,
        written=written,
        matched_by_class=dict(matched_by_class),
        clean_by_class=dict(clean_by_class),
        noisy_by_class=dict(noisy_by_class),
        unusable_by_class=dict(unusable_by_class),
        detail_count=detail_count,
        detail_sum=detail_sum,
        detail_min=detail_min,
        detail_max=detail_max,
    )


def _seed_class_counters(dataset_dir: Path) -> dict[str, int]:
    """Seed per-class counters from existing ``frame_NNNNN.jpg`` files."""
    class_counters: dict[str, int] = defaultdict(int)
    for class_dir in dataset_dir.iterdir() if dataset_dir.exists() else ():
        if class_dir.is_dir():
            class_counters[class_dir.name] = _highest_existing_frame_index(class_dir)
    return class_counters


def _write_labeled_frame(
    image: object,
    dataset_dir: Path,
    class_name: str,
    class_counters: dict[str, int],
) -> None:
    """Write one frame into an ImageFolder class directory."""
    class_dir = dataset_dir / class_name
    class_dir.mkdir(parents=True, exist_ok=True)

    class_counters[class_name] += 1
    counter = class_counters[class_name]
    filename = f"frame_{counter:05d}.jpg"
    out_path = class_dir / filename

    arr = np.asarray(image)
    cv2.imwrite(str(out_path), arr)


def _highest_existing_frame_index(class_dir: Path) -> int:
    """Return the highest ``frame_NNNNN.jpg`` index already present in a class dir."""
    highest = 0
    for path in class_dir.glob("frame_*.jpg"):
        stem = path.stem
        _, _, suffix = stem.partition("_")
        if suffix.isdigit():
            highest = max(highest, int(suffix))
    return highest
