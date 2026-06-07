"""Per-class dataset statistics.

DNT-482. Reports volume and balance per ``RoomType`` so we can spot
under-represented classes before training.
"""

from __future__ import annotations

import logging
from pathlib import Path

from scpsl_vision.domain.room_type import RoomType

logger = logging.getLogger(__name__)


def validate_balance(dataset_dir: Path, min_frames: int) -> dict[str, int]:
    """Count frames per LCZ class and warn about under-represented classes.

    Iterates subdirectories of ``dataset_dir``, counting JPEG files per known
    ``RoomType``.  Every modeled LCZ ``RoomType`` value is always present in the
    returned dict — classes with no directory default to 0.

    A ``WARNING`` is logged for any class whose count is strictly below
    ``min_frames``; classes at or above ``min_frames`` produce no log output.

    Args:
        dataset_dir: Root of the ImageFolder layout
            (e.g. ``data/dataset/``).
        min_frames: Minimum acceptable frame count per class.
            Sourced from ``DatasetSettings.min_frames_per_class``.

    Returns:
        ``dict[str, int]`` mapping ``RoomType.value`` → frame count.
        Every modeled LCZ class is always present.
    """
    # Initialise every known class to 0.
    counts: dict[str, int] = {rt.value: 0 for rt in RoomType}

    # Count files in each class subdirectory that exists on disk.
    if dataset_dir.is_dir():
        for class_dir in dataset_dir.iterdir():
            if class_dir.is_dir() and class_dir.name in counts:
                counts[class_dir.name] = sum(1 for f in class_dir.iterdir() if f.is_file())

    # Warn for under-represented classes.
    for class_name, count in counts.items():
        if count < min_frames:
            logger.warning(
                "Class %s has %d frames, which is below the minimum of %d.",
                class_name,
                count,
                min_frames,
            )

    return counts


def class_counts(dataset_dir: Path) -> dict[RoomType, int]:
    """Count frames per class folder in an ImageFolder dataset.

    Internal helper that returns a ``RoomType``-keyed dict; used as a building
    block when RoomType enum keys are needed rather than string keys.
    """
    result: dict[RoomType, int] = {}
    for rt in RoomType:
        class_dir = dataset_dir / rt.value
        if class_dir.is_dir():
            result[rt] = sum(1 for f in class_dir.iterdir() if f.is_file())
        else:
            result[rt] = 0
    return result
