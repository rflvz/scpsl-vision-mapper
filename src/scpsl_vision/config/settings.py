"""Centralized, typed settings loaded from YAML (``configs/*.yaml``).

No hyperparameter or path is hardcoded across the codebase: everything funnels
through here. Each phase has its own config section/file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import yaml


@dataclass(frozen=True)
class CaptureSettings:
    """Screen-capture + log-sync settings (Phase 1, DNT-480)."""

    sync_tolerance_ms: int = 100
    output_dir: Path = Path("data/raw")
    monitor_index: int = 1


@dataclass(frozen=True)
class DatasetSettings:
    """Dataset cleaning + build settings (Phase 1, DNT-481/482)."""

    blur_laplacian_threshold: float = 100.0
    drop_transition_frames: bool = True
    dataset_dir: Path = Path("data/dataset")
    dark_frame_threshold: float = 10.0
    min_frames_per_class: int = 200


@dataclass(frozen=True)
class ClassifierSettings:
    """Base classifier settings (Phase 2, DNT-483/484)."""

    backbone: str = "resnet18"  # or "efficientnet_b0"
    epochs: int = 20
    batch_size: int = 32
    learning_rate: float = 1e-4
    checkpoint_dir: Path = Path("models/checkpoints")


@dataclass(frozen=True)
class PipelineSettings:
    """Inference + graph pipeline settings (Phase 3, DNT-485/486/487)."""

    transition_diff_threshold: float = 0.15
    dark_frame_threshold: float = 10.0  # low-confidence on SCP-079 blackouts


def load_yaml(path: str | Path) -> dict[str, object]:
    """Load a YAML config file into a plain dict."""
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}
