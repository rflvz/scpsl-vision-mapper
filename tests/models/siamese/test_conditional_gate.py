"""Siamese modules are gated until DNT-488 recommends them."""

from __future__ import annotations

from pathlib import Path

import pytest

from scpsl_vision.models.siamese.architecture import build_siamese
from scpsl_vision.models.siamese.pair_sampler import sample_pairs
from scpsl_vision.models.siamese.train import train


def test_siamese_architecture_is_explicitly_gated() -> None:
    with pytest.raises(RuntimeError, match="siamese_recommended=true"):
        build_siamese()


def test_pair_sampler_is_explicitly_gated(tmp_path: Path) -> None:
    with pytest.raises(RuntimeError, match="siamese_recommended=true"):
        list(sample_pairs(tmp_path))


def test_siamese_train_is_explicitly_gated() -> None:
    with pytest.raises(RuntimeError, match="siamese_recommended=true"):
        train()
