"""Centralized, typed settings loaded from YAML (``configs/*.yaml``).

No hyperparameter or path is hardcoded across the codebase: everything funnels
through here. Each phase has its own config section/file.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import cast

import yaml

from scpsl_vision.capture.screen_grabber import CaptureRegion


def _as_float(value: object) -> float:
    return float(cast(str | int | float, value))


def _as_int(value: object) -> int:
    return int(cast(str | int | float, value))


@dataclass(frozen=True)
class CaptureSettings:
    """Screen-capture + log-sync settings (Phase 1, DNT-480)."""

    sync_tolerance_ms: int = 100
    output_dir: Path = Path("data/raw")
    monitor_index: int = 1
    log_path: Path = Path("data/raw/server.log")
    spike_p99_threshold_ms: int = 80  # T-021 gate before any dataset collection
    capture_region: CaptureRegion | None = None
    capture_backend: str = "mss"

    @classmethod
    def from_mapping(cls, data: dict[str, object]) -> CaptureSettings:
        """Build from a YAML ``capture`` section, ignoring unknown keys.

        Keeps ``scripts/capture.py`` logic-free: the entrypoint loads YAML and
        hands the ``capture`` sub-dict here. Path-typed fields are coerced to
        ``Path``; missing keys fall back to the dataclass defaults.
        """
        defaults = cls()

        def as_int(name: str, fallback: int) -> int:
            return int(data[name]) if name in data else fallback  # type: ignore[call-overload]

        def as_path(name: str, fallback: Path) -> Path:
            return Path(str(data[name])) if name in data else fallback

        def as_capture_region() -> CaptureRegion | None:
            raw_region = data.get("capture_region")
            if raw_region is None:
                return None
            if not isinstance(raw_region, dict):
                raise TypeError("capture_region must be a mapping")
            return CaptureRegion(
                left=int(raw_region["left"]),
                top=int(raw_region["top"]),
                width=int(raw_region["width"]),
                height=int(raw_region["height"]),
            )

        return cls(
            sync_tolerance_ms=as_int("sync_tolerance_ms", defaults.sync_tolerance_ms),
            output_dir=as_path("output_dir", defaults.output_dir),
            monitor_index=as_int("monitor_index", defaults.monitor_index),
            log_path=as_path("log_path", defaults.log_path),
            spike_p99_threshold_ms=as_int(
                "spike_p99_threshold_ms", defaults.spike_p99_threshold_ms
            ),
            capture_region=as_capture_region(),
            capture_backend=str(data.get("capture_backend", defaults.capture_backend)),
        )


@dataclass(frozen=True)
class DatasetSettings:
    """Dataset cleaning + build settings (Phase 1, DNT-481/482)."""

    blur_laplacian_threshold: float = 100.0
    noisy_laplacian_min_threshold: float = 10.0
    drop_transition_frames: bool = True
    dataset_dir: Path = Path("data/dataset")
    noisy_dataset_dir: Path = Path("data/dataset_noisy")
    dark_frame_threshold: float = 10.0
    min_frames_per_class: int = 200

    @classmethod
    def from_mapping(cls, data: dict[str, object]) -> DatasetSettings:
        """Build from a YAML ``dataset`` section, ignoring unknown keys."""
        defaults = cls()
        return cls(
            blur_laplacian_threshold=_as_float(
                data.get("blur_laplacian_threshold", defaults.blur_laplacian_threshold)
            ),
            noisy_laplacian_min_threshold=_as_float(
                data.get(
                    "noisy_laplacian_min_threshold",
                    defaults.noisy_laplacian_min_threshold,
                )
            ),
            drop_transition_frames=bool(
                data.get("drop_transition_frames", defaults.drop_transition_frames)
            ),
            dataset_dir=Path(str(data.get("dataset_dir", defaults.dataset_dir))),
            noisy_dataset_dir=Path(
                str(data.get("noisy_dataset_dir", defaults.noisy_dataset_dir))
            ),
            dark_frame_threshold=_as_float(
                data.get("dark_frame_threshold", defaults.dark_frame_threshold)
            ),
            min_frames_per_class=_as_int(
                data.get("min_frames_per_class", defaults.min_frames_per_class)
            ),
        )


@dataclass(frozen=True)
class ClassifierSettings:
    """Base classifier settings (Phase 2, DNT-483/484)."""

    backbone: str = "resnet18"  # or "efficientnet_b0"
    epochs: int = 20
    batch_size: int = 32
    learning_rate: float = 1e-4
    dataset_dir: Path = Path("data/dataset")
    include_noisy: bool = False
    noisy_dataset_dir: Path = Path("data/dataset_noisy")
    checkpoint_dir: Path = Path("models/checkpoints")

    @classmethod
    def from_mapping(cls, data: dict[str, object]) -> ClassifierSettings:
        """Build from a YAML ``classifier`` section, ignoring unknown keys."""
        defaults = cls()
        return cls(
            backbone=str(data.get("backbone", defaults.backbone)),
            epochs=_as_int(data.get("epochs", defaults.epochs)),
            batch_size=_as_int(data.get("batch_size", defaults.batch_size)),
            learning_rate=_as_float(data.get("learning_rate", defaults.learning_rate)),
            dataset_dir=Path(str(data.get("dataset_dir", defaults.dataset_dir))),
            include_noisy=bool(data.get("include_noisy", defaults.include_noisy)),
            noisy_dataset_dir=Path(
                str(data.get("noisy_dataset_dir", defaults.noisy_dataset_dir))
            ),
            checkpoint_dir=Path(str(data.get("checkpoint_dir", defaults.checkpoint_dir))),
        )


@dataclass(frozen=True)
class PipelineSettings:
    """Inference + graph pipeline settings (Phase 3, DNT-485/486/487)."""

    checkpoint_path: Path = Path("models/checkpoints/classifier.pt")
    transition_diff_threshold: float = 0.15
    dark_frame_threshold: float = 10.0  # low-confidence on SCP-079 blackouts
    renderer: str = "matplotlib"
    output_dir: Path = Path("data/runs")
    monitor_index: int = 1
    fps: int = 10
    window_process: str = "SCPSL"

    @classmethod
    def from_mapping(cls, data: dict[str, object]) -> PipelineSettings:
        """Build from a YAML ``pipeline`` section, ignoring unknown keys."""
        defaults = cls()
        return cls(
            checkpoint_path=Path(str(data.get("checkpoint_path", defaults.checkpoint_path))),
            transition_diff_threshold=_as_float(
                data.get("transition_diff_threshold", defaults.transition_diff_threshold)
            ),
            dark_frame_threshold=_as_float(
                data.get("dark_frame_threshold", defaults.dark_frame_threshold)
            ),
            renderer=str(data.get("renderer", defaults.renderer)),
            output_dir=Path(str(data.get("output_dir", defaults.output_dir))),
            monitor_index=_as_int(data.get("monitor_index", defaults.monitor_index)),
            fps=_as_int(data.get("fps", defaults.fps)),
            window_process=str(data.get("window_process", defaults.window_process)),
        )


@dataclass(frozen=True)
class EvaluationSettings:
    """Real-match validation settings (Phase 4, DNT-488)."""

    min_samples_per_class: int = 20
    siamese_class_threshold: float = 0.25
    siamese_overall_threshold: float = 0.15
    corridor_confusion_threshold: float = 0.20
    report_output_path: Path = Path("data/runs/domain_gap_report.json")

    @classmethod
    def from_mapping(cls, data: dict[str, object]) -> EvaluationSettings:
        """Build from a YAML ``evaluation`` section, ignoring unknown keys."""
        defaults = cls()
        return cls(
            min_samples_per_class=_as_int(
                data.get("min_samples_per_class", defaults.min_samples_per_class)
            ),
            siamese_class_threshold=_as_float(
                data.get("siamese_class_threshold", defaults.siamese_class_threshold)
            ),
            siamese_overall_threshold=_as_float(
                data.get("siamese_overall_threshold", defaults.siamese_overall_threshold)
            ),
            corridor_confusion_threshold=_as_float(
                data.get(
                    "corridor_confusion_threshold",
                    defaults.corridor_confusion_threshold,
                )
            ),
            report_output_path=Path(
                str(data.get("report_output_path", defaults.report_output_path))
            ),
        )


def load_yaml(path: str | Path) -> dict[str, object]:
    """Load a YAML config file into a plain dict."""
    with open(path, encoding="utf-8") as fh:
        return yaml.safe_load(fh) or {}
