"""Image transforms and data augmentation for the classifier.

DNT-483. Aggressive augmentation is applied especially to classes that get
confused (e.g. LczStraight vs LczCurve at certain angles).
"""

from __future__ import annotations


def train_transforms() -> object:
    """Augmentation pipeline for training.

    TODO(DNT-483): implement torchvision transforms.
    """
    raise NotImplementedError("DNT-483: implement train transforms")


def eval_transforms() -> object:
    """Deterministic transforms for evaluation/inference.

    TODO(DNT-483): implement torchvision transforms.
    """
    raise NotImplementedError("DNT-483: implement eval transforms")
