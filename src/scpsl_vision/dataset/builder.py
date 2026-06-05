"""Write labeled frames into torchvision ``ImageFolder`` layout.

DNT-482. One directory per class:

    data/dataset/LczStraight/frame_00001.jpg
    data/dataset/LczCurve/...
    data/dataset/Lcz914/...
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

from scpsl_vision.capture.synchronizer import LabeledFrame


def build_dataset(frames: Iterable[LabeledFrame], dataset_dir: Path) -> None:
    """Persist labeled frames into per-class folders, applying cleaning filters.

    TODO(DNT-481/482): wire cleaning + write frames per RoomType folder.
    """
    raise NotImplementedError("DNT-482: implement ImageFolder dataset builder")
