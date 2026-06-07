"""Tests for dataset/stats.validate_balance — DNT-482.

Uses pytest's tmp_path fixture to create a fake ImageFolder layout.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pytest

from scpsl_vision.dataset.stats import validate_balance
from scpsl_vision.domain.room_type import RoomType

# All modeled LCZ class string values (what the directories are named).
ALL_LCZ_VALUES = [rt.value for rt in RoomType]


# ---------------------------------------------------------------------------
# Fixture helpers
# ---------------------------------------------------------------------------


def make_class_dir(dataset_dir: Path, room_type: RoomType, count: int) -> None:
    """Create a class directory with ``count`` dummy .jpg files."""
    class_dir = dataset_dir / room_type.value
    class_dir.mkdir(parents=True, exist_ok=True)
    for i in range(1, count + 1):
        (class_dir / f"frame_{i:05d}.jpg").write_bytes(b"dummy")


# ---------------------------------------------------------------------------
# T-010 tests (RED phase)
# ---------------------------------------------------------------------------


def test_all_lcz_classes_present_even_at_zero(tmp_path: Path) -> None:
    """All modeled LCZ class keys are in the result even when dirs are empty/missing."""
    # Create only 3 class dirs; every other class should still appear at count 0.
    make_class_dir(tmp_path, RoomType.LCZ_STRAIGHT, 5)
    make_class_dir(tmp_path, RoomType.LCZ_CURVE, 3)
    make_class_dir(tmp_path, RoomType.LCZ_CROSSING, 1)

    result = validate_balance(tmp_path, min_frames=200)

    assert set(result.keys()) == set(ALL_LCZ_VALUES)
    # Classes that exist have their counts.
    assert result[RoomType.LCZ_STRAIGHT.value] == 5
    assert result[RoomType.LCZ_CURVE.value] == 3
    assert result[RoomType.LCZ_CROSSING.value] == 1
    # Classes that were never created are 0.
    assert result[RoomType.LCZ_T_CROSS.value] == 0
    assert result[RoomType.LCZ_914.value] == 0
    assert result[RoomType.LCZ_CHECKPOINT_A.value] == 0
    assert result[RoomType.LCZ_CHECKPOINT_B.value] == 0


def test_warning_logged_for_class_below_min_frames(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """A WARNING is logged for each class with count < min_frames."""
    make_class_dir(tmp_path, RoomType.LCZ_STRAIGHT, 100)  # below 200

    with caplog.at_level(logging.WARNING):
        validate_balance(tmp_path, min_frames=200)

    # At least the LczStraight class and all the missing classes should warn.
    warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warning_messages) >= 1
    # At least one warning mentions the under-represented class.
    assert any(RoomType.LCZ_STRAIGHT.value in m for m in warning_messages)


def test_no_warning_when_class_meets_min_frames(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """No WARNING is logged for a class that meets or exceeds min_frames."""
    # Give every modeled class exactly min_frames (200) files.
    for rt in RoomType:
        make_class_dir(tmp_path, rt, 200)

    with caplog.at_level(logging.WARNING):
        validate_balance(tmp_path, min_frames=200)

    warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    assert warning_messages == []


def test_no_warning_when_class_exceeds_min_frames(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """No WARNING for a class with count > min_frames."""
    make_class_dir(tmp_path, RoomType.LCZ_STRAIGHT, 300)

    with caplog.at_level(logging.WARNING):
        # All other classes will be 0 and will warn; check only that
        # LczStraight (300 frames) does NOT generate a warning.
        result = validate_balance(tmp_path, min_frames=200)

    assert result[RoomType.LCZ_STRAIGHT.value] == 300
    warning_texts = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    # LczStraight must NOT appear in any warning.
    assert not any(RoomType.LCZ_STRAIGHT.value in t for t in warning_texts)


def test_return_type_is_dict_str_int(tmp_path: Path) -> None:
    """validate_balance returns dict[str, int]."""
    result = validate_balance(tmp_path, min_frames=200)
    assert isinstance(result, dict)
    for key, value in result.items():
        assert isinstance(key, str)
        assert isinstance(value, int)


def test_empty_dataset_dir_returns_all_zeros_and_warns(
    tmp_path: Path, caplog: pytest.LogCaptureFixture
) -> None:
    """An empty dataset dir returns 0 counts for all classes and warns for all."""
    with caplog.at_level(logging.WARNING):
        result = validate_balance(tmp_path, min_frames=200)

    assert set(result.keys()) == set(ALL_LCZ_VALUES)
    assert all(v == 0 for v in result.values())
    warning_messages = [r.message for r in caplog.records if r.levelno == logging.WARNING]
    assert len(warning_messages) == len(ALL_LCZ_VALUES)  # one per class
