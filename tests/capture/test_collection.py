"""Tests for capture collection orchestration helpers."""

from __future__ import annotations

from pathlib import Path

from scpsl_vision.capture.collection import dataset_is_complete
from scpsl_vision.domain.room_type import RoomType


def _write_frames(dataset_dir: Path, room_type: RoomType, count: int) -> None:
    class_dir = dataset_dir / room_type.value
    class_dir.mkdir(parents=True, exist_ok=True)
    for index in range(count):
        (class_dir / f"frame_{index:05d}.jpg").write_bytes(b"fake")


def test_dataset_is_complete_when_every_class_reaches_minimum(tmp_path: Path) -> None:
    for room_type in RoomType:
        _write_frames(tmp_path, room_type, 2)

    assert dataset_is_complete(tmp_path, min_frames_per_class=2) is True


def test_dataset_is_not_complete_when_any_class_is_below_minimum(tmp_path: Path) -> None:
    for room_type in RoomType:
        _write_frames(tmp_path, room_type, 2)
    missing_class_dir = tmp_path / RoomType.LCZ_914.value
    next(missing_class_dir.glob("*.jpg")).unlink()

    assert dataset_is_complete(tmp_path, min_frames_per_class=2) is False
