"""Per-class dataset statistics.

DNT-482. Reports volume and balance per ``RoomType`` so we can spot
under-represented classes before training.
"""

from __future__ import annotations

from pathlib import Path

from scpsl_vision.domain.room_type import RoomType


def class_counts(dataset_dir: Path) -> dict[RoomType, int]:
    """Count frames per class folder in an ImageFolder dataset.

    TODO(DNT-482): implement folder scan + counts.
    """
    raise NotImplementedError("DNT-482: implement per-class counting")
