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

    TODO(DNT-483): implement with torchvision backbones + new head.
    """
    raise NotImplementedError("DNT-483: implement classifier architecture")
