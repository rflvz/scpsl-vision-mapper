"""Classifier modules fail clearly when optional ML deps are absent."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

from scpsl_vision.config.settings import ClassifierSettings
from scpsl_vision.models.classifier.architecture import build_classifier
from scpsl_vision.models.classifier.evaluate import evaluate
from scpsl_vision.models.classifier.train import train
from scpsl_vision.models.classifier.transforms import eval_transforms, train_transforms

pytestmark = pytest.mark.skipif(
    importlib.util.find_spec("torch") is not None,
    reason="This test documents the base-env optional dependency behavior.",
)


def test_build_classifier_reports_missing_ml_extra() -> None:
    with pytest.raises(RuntimeError, match="uv sync --extra ml"):
        build_classifier("resnet18", num_classes=2)


def test_transforms_report_missing_ml_extra() -> None:
    with pytest.raises(RuntimeError, match="uv sync --extra ml"):
        train_transforms()
    with pytest.raises(RuntimeError, match="uv sync --extra ml"):
        eval_transforms()


def test_train_reports_missing_ml_extra(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="uv sync --extra ml"):
        train(ClassifierSettings(dataset_dir=tmp_path))


def test_evaluate_reports_missing_ml_extra(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="uv sync --extra ml"):
        evaluate(str(tmp_path / "missing.pt"), str(tmp_path))
