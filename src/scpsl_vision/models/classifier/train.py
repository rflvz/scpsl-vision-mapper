"""Train the base classifier.

DNT-483. Fine-tunes the backbone on the LCZ ImageFolder dataset, applies
augmentation, and saves weights + metrics to the checkpoint dir.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

from scpsl_vision.config.settings import ClassifierSettings
from scpsl_vision.models.classifier.architecture import build_classifier
from scpsl_vision.models.classifier.transforms import train_transforms


def train(settings: ClassifierSettings) -> dict[str, object]:
    """Run the training loop and persist the best checkpoint.

    This is intentionally simple and production-usable: ImageFolder dataset,
    cross-entropy, Adam, checkpoint with class names and config. More advanced
    validation splits can be layered on later without changing the CLI contract.
    """
    try:
        import torch
        from torch.utils.data import DataLoader
        from torchvision.datasets import ImageFolder
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Classifier training requires optional ML dependencies. "
            "Install them with: uv sync --extra ml"
        ) from exc

    dataset_dir = Path(settings.dataset_dir)
    if not dataset_dir.is_dir():
        raise FileNotFoundError(f"dataset_dir does not exist: {dataset_dir}")

    dataset = ImageFolder(str(dataset_dir), transform=train_transforms())
    if len(dataset) == 0:
        raise ValueError(f"dataset_dir has no images: {dataset_dir}")

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model = cast(Any, build_classifier(settings.backbone, num_classes=len(dataset.classes)))
    model = model.to(device)

    loader = DataLoader(dataset, batch_size=settings.batch_size, shuffle=True, num_workers=0)
    criterion = torch.nn.CrossEntropyLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=settings.learning_rate)

    last_loss = 0.0
    model.train()
    for _epoch in range(settings.epochs):
        running_loss = 0.0
        seen = 0
        for inputs, targets in loader:
            inputs = inputs.to(device)
            targets = targets.to(device)
            optimizer.zero_grad(set_to_none=True)
            logits = model(inputs)
            loss = criterion(logits, targets)
            loss.backward()
            optimizer.step()
            batch_size = int(inputs.shape[0])
            running_loss += float(loss.item()) * batch_size
            seen += batch_size
        last_loss = running_loss / max(seen, 1)

    settings.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    checkpoint_path = settings.checkpoint_dir / "classifier.pt"
    torch.save(
        {
            "model_state_dict": model.state_dict(),
            "classes": dataset.classes,
            "backbone": settings.backbone,
            "epochs": settings.epochs,
            "last_loss": last_loss,
        },
        checkpoint_path,
    )

    result: dict[str, object] = {
        "checkpoint_path": str(checkpoint_path),
        "classes": dataset.classes,
        "num_samples": len(dataset),
        "last_loss": last_loss,
    }
    print(result)
    return result
