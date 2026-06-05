"""Evaluate the base classifier and analyze per-class confusion.

DNT-484. Computes per-class metrics (confusion matrix, accuracy/recall) on the
local-server hold-out, to diagnose which classes the model confuses.
"""

from __future__ import annotations


def evaluate(checkpoint_path: str, dataset_dir: str) -> dict[str, object]:
    """Return per-class metrics and a confusion matrix.

    TODO(DNT-484): implement evaluation + confusion matrix.
    """
    raise NotImplementedError("DNT-484: implement evaluation + confusion matrix")
