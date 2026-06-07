"""Siamese pair-sampling gate (conditional, Phase 5)."""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path


def sample_pairs(dataset_dir: Path) -> Iterator[tuple[object, object, int]]:
    """Refuse pair generation before the Phase-4 siamese gate is satisfied."""
    raise RuntimeError(
        "DNT-489 is conditional. Do not sample siamese pairs until DNT-488 has "
        f"explicitly produced siamese_recommended=true. Dataset: {dataset_dir}"
    )
    yield from ()
