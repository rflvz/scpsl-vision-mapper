"""Tests for targeted dataset collection planning."""

from __future__ import annotations

from pathlib import Path

import pytest

from scpsl_vision.dataset.collection_plan import estimate_capture_minutes, plan_collection
from scpsl_vision.domain.room_type import RoomType


def _write_frames(dataset_dir: Path, room_type: RoomType, count: int) -> None:
    class_dir = dataset_dir / room_type.value
    class_dir.mkdir(parents=True)
    for index in range(count):
        (class_dir / f"frame_{index + 1:05d}.jpg").write_bytes(b"jpg")


def test_plan_collection_returns_only_under_target_classes(tmp_path: Path) -> None:
    _write_frames(tmp_path, RoomType.LCZ_STRAIGHT, 10)
    _write_frames(tmp_path, RoomType.LCZ_CURVE, 5)

    needs = plan_collection(tmp_path, target_per_class=10)

    room_types = [need.room_type for need in needs]
    assert RoomType.LCZ_STRAIGHT not in room_types
    assert RoomType.LCZ_CURVE in room_types
    curve = next(need for need in needs if need.room_type is RoomType.LCZ_CURVE)
    assert curve.current == 5
    assert curve.missing == 5
    assert "corner" in curve.hint


def test_plan_collection_sorts_most_missing_first(tmp_path: Path) -> None:
    _write_frames(tmp_path, RoomType.LCZ_STRAIGHT, 9)
    _write_frames(tmp_path, RoomType.LCZ_CURVE, 1)

    needs = plan_collection(tmp_path, target_per_class=10)

    assert needs[0].missing >= needs[1].missing
    assert needs[0].room_type is not RoomType.LCZ_STRAIGHT


def test_estimate_capture_minutes() -> None:
    needs = plan_collection(Path("missing-dir"), target_per_class=10)

    assert estimate_capture_minutes(needs, usable_fps=5) == pytest.approx(
        len(RoomType) * 10 / 5 / 60
    )


def test_estimate_capture_minutes_requires_positive_fps() -> None:
    with pytest.raises(ValueError, match="usable_fps"):
        estimate_capture_minutes([], usable_fps=0)
