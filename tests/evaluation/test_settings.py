"""Tests for EvaluationSettings (DNT-488)."""

from __future__ import annotations

from dataclasses import FrozenInstanceError
from pathlib import Path

import pytest

from scpsl_vision.config.settings import EvaluationSettings, load_yaml


def test_evaluation_settings_defaults_are_typed() -> None:
    settings = EvaluationSettings()

    assert settings.min_samples_per_class == 20
    assert settings.siamese_class_threshold == 0.25
    assert settings.siamese_overall_threshold == 0.15
    assert settings.corridor_confusion_threshold == 0.20
    assert isinstance(settings.report_output_path, Path)


def test_evaluation_settings_is_frozen() -> None:
    settings = EvaluationSettings()

    with pytest.raises(FrozenInstanceError):
        settings.min_samples_per_class = 1  # type: ignore[misc]


def test_evaluation_settings_from_yaml_mapping() -> None:
    raw = load_yaml("configs/evaluation.yaml")

    settings = EvaluationSettings.from_mapping(raw["evaluation"])  # type: ignore[arg-type]

    assert settings.report_output_path == Path("data/runs/domain_gap_report.json")
    assert settings.min_samples_per_class == 20
