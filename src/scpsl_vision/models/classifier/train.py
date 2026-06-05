"""Train the base classifier.

DNT-483. Fine-tunes the backbone on the LCZ ImageFolder dataset, applies
augmentation, and saves weights + metrics to the checkpoint dir.
"""

from __future__ import annotations

from scpsl_vision.config.settings import ClassifierSettings


def train(settings: ClassifierSettings) -> None:
    """Run the training loop and persist the best checkpoint.

    TODO(DNT-483): implement training loop, checkpointing, metric logging.
    """
    raise NotImplementedError("DNT-483: implement training loop")
