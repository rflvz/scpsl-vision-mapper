"""Siamese network architecture gate (conditional, Phase 5).

DNT-489 must not be implemented until Phase 4 explicitly writes
``siamese_recommended=true``. This module therefore fails loudly instead of
silently creating an unapproved contingency model.
"""

from __future__ import annotations


def build_siamese(embedding_dim: int = 128) -> object:
    """Refuse to build the conditional siamese model before the Phase-4 gate."""
    raise RuntimeError(
        "DNT-489 is conditional. Do not build the siamese model until "
        "DNT-488 has explicitly produced siamese_recommended=true. "
        f"Requested embedding_dim={embedding_dim}."
    )
