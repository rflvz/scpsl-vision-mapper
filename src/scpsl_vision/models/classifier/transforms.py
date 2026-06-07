"""Image transforms and data augmentation for the classifier.

DNT-483. Aggressive augmentation is applied especially to classes that get
confused (e.g. LczStraight vs LczCurve at certain angles).
"""

from __future__ import annotations


def train_transforms() -> object:
    """Augmentation pipeline for training.

    Uses moderate visual augmentation for lighting/motion variation while
    preserving the room label.
    """
    try:
        from torchvision import transforms
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Classifier transforms require torchvision. Install with: uv sync --extra ml"
        ) from exc

    return transforms.Compose(
        [
            transforms.Resize((256, 256)),
            transforms.RandomResizedCrop((224, 224), scale=(0.8, 1.0)),
            transforms.ColorJitter(brightness=0.25, contrast=0.25, saturation=0.15),
            transforms.RandomApply([transforms.GaussianBlur(kernel_size=3)], p=0.15),
            transforms.ToTensor(),
            transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        ]
    )


def eval_transforms() -> object:
    """Deterministic transforms for evaluation/inference.

    Mirrors the model input size without stochastic augmentation.
    """
    try:
        from torchvision import transforms
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Classifier transforms require torchvision. Install with: uv sync --extra ml"
        ) from exc

    return transforms.Compose(
        [
            transforms.Resize((224, 224)),
            transforms.ToTensor(),
            transforms.Normalize(mean=(0.485, 0.456, 0.406), std=(0.229, 0.224, 0.225)),
        ]
    )
