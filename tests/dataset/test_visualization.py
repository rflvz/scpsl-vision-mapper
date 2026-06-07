"""Tests for dataset sample visualization."""

from __future__ import annotations

from pathlib import Path

import cv2
import numpy as np

from scpsl_vision.capture.screen_grabber import CapturedFrame
from scpsl_vision.capture.synchronizer import LabeledFrame
from scpsl_vision.dataset.visualization import make_labeled_contact_sheet
from scpsl_vision.domain.room_type import RoomType


def make_labeled_frame(idx: int) -> LabeledFrame:
    image = np.full((120, 160, 3), fill_value=idx * 20, dtype=np.uint8)
    return LabeledFrame(
        frame=CapturedFrame(timestamp_ms=1000 + idx, image=image),
        room_type=RoomType.LCZ_T_CROSS,
        is_transition=False,
        sync_delta_ms=idx,
    )


def test_make_labeled_contact_sheet_writes_nine_labeled_samples(tmp_path: Path) -> None:
    out_path = tmp_path / "samples.jpg"

    written = make_labeled_contact_sheet(
        [make_labeled_frame(i) for i in range(12)],
        out_path=out_path,
        sample_count=9,
        tile_size=(160, 90),
        columns=3,
    )

    assert written == 9
    assert out_path.exists()
    sheet = cv2.imread(str(out_path))
    assert sheet is not None
    assert sheet.shape[:2] == (270, 480)


def test_make_labeled_contact_sheet_handles_no_samples(tmp_path: Path) -> None:
    out_path = tmp_path / "empty.jpg"

    written = make_labeled_contact_sheet([], out_path=out_path)

    assert written == 0
    assert not out_path.exists()
