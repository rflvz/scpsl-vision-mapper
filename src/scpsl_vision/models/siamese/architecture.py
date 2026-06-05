"""Siamese network architecture (conditional, Phase 5).

DNT-489. Shared-weight embedding network; at inference the current frame's
embedding is compared against per-class prototypes.
"""

from __future__ import annotations


def build_siamese(embedding_dim: int = 128) -> object:
    """Build the shared-weight embedding network.

    TODO(DNT-489): implement only if Phase 4 justifies it.
    """
    raise NotImplementedError("DNT-489: conditional — implement if domain gap is large")
