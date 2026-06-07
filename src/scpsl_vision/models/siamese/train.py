"""Siamese training gate (conditional, Phase 5)."""

from __future__ import annotations


def train() -> None:
    """Refuse training before the Phase-4 siamese gate is satisfied."""
    raise RuntimeError(
        "DNT-489 is conditional. Do not train the siamese net until DNT-488 has "
        "explicitly produced siamese_recommended=true."
    )
