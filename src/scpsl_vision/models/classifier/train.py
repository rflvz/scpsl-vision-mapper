"""Train the base classifier.

DNT-483. Fine-tunes the backbone on the LCZ ImageFolder dataset, applies
augmentation, and saves weights + metrics to the checkpoint dir.
"""

from __future__ import annotations

from collections.abc import Sequence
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

    transform = train_transforms()
    dataset = ImageFolder(str(dataset_dir), transform=transform)
    if len(dataset) == 0:
        raise ValueError(f"dataset_dir has no images: {dataset_dir}")

    if settings.include_noisy:
        noisy_dir = Path(settings.noisy_dataset_dir)
        if not noisy_dir.is_dir():
            raise FileNotFoundError(f"noisy_dataset_dir does not exist: {noisy_dir}")
        noisy_dataset = ImageFolder(str(noisy_dir), transform=transform)
        if len(noisy_dataset) == 0:
            raise ValueError(f"noisy_dataset_dir has no images: {noisy_dir}")
        dataset = _CombinedImageFolder(
            [
                dataset,
                _ClassAlignedImageFolder(noisy_dataset, dataset.classes),
            ],
            dataset.classes,
        )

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
        "include_noisy": settings.include_noisy,
        "last_loss": last_loss,
    }
    print(result)
    return result


class _ClassAlignedImageFolder:
    """ImageFolder adapter that remaps a partial noisy dataset onto clean classes."""

    def __init__(self, dataset: Any, classes: Sequence[str]) -> None:
        self._dataset = dataset
        self.classes = list(classes)
        class_to_idx = {name: index for index, name in enumerate(self.classes)}
        self.samples: list[tuple[str, int]] = []
        for path, target in dataset.samples:
            class_name = dataset.classes[target]
            if class_name in class_to_idx:
                self.samples.append((path, class_to_idx[class_name]))

        if not self.samples:
            raise ValueError("noisy_dataset_dir has no classes matching dataset_dir")

    def __len__(self) -> int:
        return len(self.samples)

    def __getitem__(self, index: int) -> tuple[object, int]:
        path, target = self.samples[index]
        sample = self._dataset.loader(path)
        if self._dataset.transform is not None:
            sample = self._dataset.transform(sample)
        if self._dataset.target_transform is not None:
            target = self._dataset.target_transform(target)
        return sample, target


class _CombinedImageFolder:
    """Minimal concat dataset that preserves the ImageFolder ``classes`` contract."""

    def __init__(self, datasets: Sequence[Any], classes: Sequence[str]) -> None:
        self.datasets = list(datasets)
        self.classes = list(classes)
        self._lengths = [len(dataset) for dataset in self.datasets]

    def __len__(self) -> int:
        return sum(self._lengths)

    def __getitem__(self, index: int) -> tuple[object, int]:
        if index < 0:
            index = len(self) + index
        for dataset, length in zip(self.datasets, self._lengths, strict=True):
            if index < length:
                return cast(tuple[object, int], dataset[index])
            index -= length
        raise IndexError(index)
