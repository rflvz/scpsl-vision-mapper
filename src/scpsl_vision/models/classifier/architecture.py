"""Base classifier architecture.

DNT-483. Fine-tunes a ResNet18 or EfficientNet-B0 backbone to predict the
``RoomType`` from a single frame. Backbone is selected via config.
"""

from __future__ import annotations


def build_classifier(backbone: str, num_classes: int) -> object:
    """Build a fine-tunable classifier with the given backbone.

    Args:
        backbone: "resnet18" or "efficientnet_b0".
        num_classes: number of RoomType classes in the current scope.

    Torch/Torchvision are optional ``ml`` dependencies, so imports are lazy.
    """
    try:
        import torch.nn as nn
        from torchvision import models
    except ModuleNotFoundError as exc:
        raise RuntimeError(
            "Classifier training requires the optional ML dependencies. "
            "Install them with: uv sync --extra ml"
        ) from exc

    normalized = backbone.lower()
    if normalized == "resnet18":
        model = models.resnet18(weights=None)
        model.fc = nn.Linear(model.fc.in_features, num_classes)
        return model
    if normalized == "efficientnet_b0":
        model = models.efficientnet_b0(weights=None)
        in_features = model.classifier[1].in_features
        model.classifier[1] = nn.Linear(in_features, num_classes)
        return model

    raise ValueError("backbone must be 'resnet18' or 'efficientnet_b0'")
