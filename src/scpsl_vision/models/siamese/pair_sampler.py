"""Auto-generate positive/negative training pairs from the server dataset.

DNT-489. Positive pair = two frames of the same RoomType; negative pair = two
frames of different RoomType. No extra labeling needed — the server dataset
labels are reused.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def sample_pairs(dataset_dir: Path) -> Iterator[tuple[object, object, int]]:
    """Yield (frame_a, frame_b, is_positive) training pairs.

    TODO(DNT-489): implement balanced positive/negative sampling.
    """
    raise NotImplementedError("DNT-489: conditional — implement pair sampling")
