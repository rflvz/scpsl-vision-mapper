"""Evaluate the base classifier and analyze per-class confusion.

DNT-484. Computes per-class metrics (confusion matrix, accuracy/recall) on the
local-server hold-out, to diagnose which classes the model confuses.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import numpy as np

from scpsl_vision.models.classifier.architecture import build_classifier
from scpsl_vision.models.classifier.transforms import eval_transforms


def evaluate(checkpoint_path: str, dataset_dir: str) -> dict[str, object]:
    """Return per-class metrics and a confusion matrix.

    Loads the checkpoint emitted by ``train`` and computes overall accuracy,
    per-class recall, and a confusion matrix over an ImageFolder dataset.
    """
    try:
        import torch
        from torch.utils.data import DataLoader
        from torchvision.datasets import ImageFolder
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Classifier evaluation requires optional ML dependencies. "
            "Install them with: uv sync --extra ml"
        ) from exc

    ckpt_path = Path(checkpoint_path)
    data_path = Path(dataset_dir)
    if not ckpt_path.is_file():
        raise FileNotFoundError(f"checkpoint not found: {ckpt_path}")
    if not data_path.is_dir():
        raise FileNotFoundError(f"dataset_dir does not exist: {data_path}")

    checkpoint = torch.load(ckpt_path, map_location="cpu")
    classes = list(checkpoint["classes"])
    model = cast(Any, build_classifier(str(checkpoint["backbone"]), num_classes=len(classes)))
    model.load_state_dict(checkpoint["model_state_dict"])
    model.eval()

    dataset = ImageFolder(str(data_path), transform=eval_transforms())
    if dataset.classes != classes:
        raise ValueError(
            f"dataset classes {dataset.classes!r} do not match checkpoint classes {classes!r}"
        )

    loader = DataLoader(dataset, batch_size=32, shuffle=False, num_workers=0)
    confusion = np.zeros((len(classes), len(classes)), dtype=np.int64)
    correct = 0
    total = 0
    with torch.no_grad():
        for inputs, targets in loader:
            logits = model(inputs)
            preds = torch.argmax(logits, dim=1)
            for target, pred in zip(targets.tolist(), preds.tolist(), strict=True):
                confusion[target, pred] += 1
                correct += int(target == pred)
                total += 1

    recalls: dict[str, float] = {}
    for idx, class_name in enumerate(classes):
        row_total = int(confusion[idx].sum())
        recalls[class_name] = (
            float(confusion[idx, idx]) / row_total if row_total > 0 else 0.0
        )

    return {
        "accuracy": float(correct) / total if total > 0 else 0.0,
        "num_samples": total,
        "classes": classes,
        "per_class_recall": recalls,
        "confusion_matrix": confusion.tolist(),
    }
