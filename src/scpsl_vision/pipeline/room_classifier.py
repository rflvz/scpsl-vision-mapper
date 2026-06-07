"""Runtime room classifier adapter for the live pipeline."""

from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import cv2
import numpy as np
from PIL import Image

from scpsl_vision.domain.room_type import RoomType
from scpsl_vision.models.classifier.architecture import build_classifier
from scpsl_vision.models.classifier.transforms import eval_transforms


class RoomClassifier:
    """Load a trained base classifier checkpoint and predict ``RoomType``."""

    def __init__(self, checkpoint_path: Path) -> None:
        try:
            import torch
        except ModuleNotFoundError as exc:
            raise RuntimeError(
                "Live classification requires optional ML dependencies. "
                "Install them with: uv sync --extra ml"
            ) from exc

        if not checkpoint_path.is_file():
            raise FileNotFoundError(f"checkpoint_path does not exist: {checkpoint_path}")

        self._torch = torch
        checkpoint = torch.load(checkpoint_path, map_location="cpu")
        self.classes = [str(value) for value in checkpoint["classes"]]
        self.model = cast(
            Any,
            build_classifier(str(checkpoint["backbone"]), num_classes=len(self.classes)),
        )
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()
        self.transform = cast(Any, eval_transforms())

    def predict(self, frame: object) -> tuple[RoomType, float]:
        """Predict the room type and confidence for a BGR frame."""
        image = _bgr_to_pil(frame)
        tensor = self.transform(image).unsqueeze(0)
        with self._torch.no_grad():
            logits = self.model(tensor)
            probs = self._torch.softmax(logits, dim=1)
            confidence, index = self._torch.max(probs, dim=1)
        room = RoomType.from_exiled(self.classes[int(index.item())])
        if room is None:
            raise ValueError(f"checkpoint class is outside modeled scope: {self.classes[index]}")
        return room, float(confidence.item())


def _bgr_to_pil(frame: object) -> Image.Image:
    arr = np.asarray(frame)
    if arr.ndim == 2:
        rgb = cv2.cvtColor(arr, cv2.COLOR_GRAY2RGB)
    else:
        rgb = cv2.cvtColor(arr, cv2.COLOR_BGR2RGB)
    return Image.fromarray(rgb)
