"""Tests for live pipeline runner readiness checks."""

from __future__ import annotations

from pathlib import Path

import pytest

from scpsl_vision.config.settings import PipelineSettings
from scpsl_vision.pipeline.runner import run


def test_run_fails_fast_when_checkpoint_is_missing(tmp_path: Path) -> None:
    settings = PipelineSettings(checkpoint_path=tmp_path / "missing.pt")

    with pytest.raises(FileNotFoundError, match="checkpoint_path"):
        run(settings)
