"""Tests for config/settings — DNT-480.

Covers the new spike-gate field and the YAML->dataclass mapping used by the
capture entrypoint so the script stays logic-free.
"""

from __future__ import annotations

from pathlib import Path

from scpsl_vision.capture.screen_grabber import CaptureRegion
from scpsl_vision.config.settings import (
    CaptureSettings,
    ClassifierSettings,
    DatasetSettings,
    PipelineSettings,
)


def test_capture_settings_has_spike_threshold_default() -> None:
    settings = CaptureSettings()
    assert settings.spike_p99_threshold_ms == 80


def test_capture_settings_has_log_path_default() -> None:
    settings = CaptureSettings()
    assert isinstance(settings.log_path, Path)


def test_from_mapping_reads_known_fields() -> None:
    settings = CaptureSettings.from_mapping(
        {
            "monitor_index": 2,
            "sync_tolerance_ms": 120,
            "log_path": "data/raw/server.log",
            "output_dir": "data/raw",
            "spike_p99_threshold_ms": 50,
            "capture_backend": "wgc",
        }
    )
    assert settings.monitor_index == 2
    assert settings.sync_tolerance_ms == 120
    assert settings.log_path == Path("data/raw/server.log")
    assert settings.output_dir == Path("data/raw")
    assert settings.spike_p99_threshold_ms == 50
    assert settings.capture_backend == "wgc"


def test_from_mapping_uses_defaults_for_missing_keys() -> None:
    settings = CaptureSettings.from_mapping({})
    assert settings == CaptureSettings()


def test_from_mapping_ignores_unknown_keys() -> None:
    settings = CaptureSettings.from_mapping({"monitor_index": 3, "bogus": "x"})
    assert settings.monitor_index == 3


def test_from_mapping_reads_capture_region() -> None:
    settings = CaptureSettings.from_mapping(
        {
            "capture_region": {
                "left": 10,
                "top": 20,
                "width": 640,
                "height": 480,
            }
        }
    )

    assert settings.capture_region == CaptureRegion(
        left=10,
        top=20,
        width=640,
        height=480,
    )


def test_dataset_settings_from_mapping_reads_paths_and_thresholds() -> None:
    settings = DatasetSettings.from_mapping(
        {
            "blur_laplacian_threshold": 42.5,
            "noisy_laplacian_min_threshold": 7.5,
            "drop_transition_frames": False,
            "dataset_dir": "data/custom-dataset",
            "noisy_dataset_dir": "data/custom-dataset-noisy",
            "dark_frame_threshold": 12.5,
            "min_frames_per_class": 123,
        }
    )

    assert settings.blur_laplacian_threshold == 42.5
    assert settings.noisy_laplacian_min_threshold == 7.5
    assert settings.drop_transition_frames is False
    assert settings.dataset_dir == Path("data/custom-dataset")
    assert settings.noisy_dataset_dir == Path("data/custom-dataset-noisy")
    assert settings.dark_frame_threshold == 12.5
    assert settings.min_frames_per_class == 123


def test_classifier_settings_from_mapping_reads_dataset_and_checkpoint_paths() -> None:
    settings = ClassifierSettings.from_mapping(
        {
            "backbone": "efficientnet_b0",
            "epochs": 2,
            "batch_size": 4,
            "learning_rate": 0.01,
            "dataset_dir": "data/dataset",
            "include_noisy": True,
            "noisy_dataset_dir": "data/dataset_noisy",
            "checkpoint_dir": "models/custom",
        }
    )

    assert settings.backbone == "efficientnet_b0"
    assert settings.epochs == 2
    assert settings.batch_size == 4
    assert settings.learning_rate == 0.01
    assert settings.dataset_dir == Path("data/dataset")
    assert settings.include_noisy is True
    assert settings.noisy_dataset_dir == Path("data/dataset_noisy")
    assert settings.checkpoint_dir == Path("models/custom")


def test_pipeline_settings_from_mapping_reads_runtime_paths() -> None:
    settings = PipelineSettings.from_mapping(
        {
            "checkpoint_path": "models/checkpoints/best.pt",
            "transition_diff_threshold": 0.25,
            "dark_frame_threshold": 8.0,
            "renderer": "pygame",
            "output_dir": "data/runs/live",
            "monitor_index": 2,
            "fps": 15,
            "window_process": "SCPSL.exe",
        }
    )

    assert settings.checkpoint_path == Path("models/checkpoints/best.pt")
    assert settings.transition_diff_threshold == 0.25
    assert settings.dark_frame_threshold == 8.0
    assert settings.renderer == "pygame"
    assert settings.output_dir == Path("data/runs/live")
    assert settings.monitor_index == 2
    assert settings.fps == 15
    assert settings.window_process == "SCPSL.exe"
