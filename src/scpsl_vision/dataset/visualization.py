"""Visual QA helpers for labeled SCP:SL frames.

These helpers create contact sheets that make label quality auditable by a
human before training. A room classifier dataset is only as good as its labels;
showing the assigned room and synchronization delta on top of the frame catches
bad monitor selection, stale logs, clock gaps, and room-mapping drift early.
"""

from __future__ import annotations

from collections.abc import Iterable
from pathlib import Path

import cv2
import numpy as np

from scpsl_vision.capture.synchronizer import LabeledFrame


def make_labeled_contact_sheet(
    frames: Iterable[LabeledFrame],
    out_path: Path,
    sample_count: int = 9,
    tile_size: tuple[int, int] = (480, 270),
    columns: int = 3,
) -> int:
    """Write a contact sheet of labeled frames and return the samples written.

    Args:
        frames: Labeled frames already filtered by synchronization tolerance.
        out_path: Destination image path.
        sample_count: Maximum number of frames to include.
        tile_size: ``(width, height)`` for each frame tile.
        columns: Number of columns in the contact sheet.

    Returns:
        Number of samples rendered. If no samples are available, no file is
        written and ``0`` is returned.
    """
    selected = list(_take(frames, sample_count))
    if not selected:
        return 0

    tiles = [_render_tile(frame, tile_size) for frame in selected]
    rows = _rows_with_padding(tiles, columns)
    sheet = np.vstack([np.hstack(row) for row in rows])

    out_path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(out_path), sheet)
    return len(selected)


def _take(frames: Iterable[LabeledFrame], count: int) -> Iterable[LabeledFrame]:
    for idx, frame in enumerate(frames):
        if idx >= count:
            return
        yield frame


def _render_tile(frame: LabeledFrame, tile_size: tuple[int, int]) -> np.ndarray:
    width, height = tile_size
    image = np.asarray(frame.frame.image)
    tile = cv2.resize(image, (width, height))

    room = frame.room_type.value
    label = f"{room} | {frame.sync_delta_ms} ms"
    color = (0, 255, 0) if not frame.is_transition else (0, 191, 255)

    cv2.rectangle(tile, (0, 0), (width, 42), (0, 0, 0), -1)
    cv2.putText(
        tile,
        label,
        (10, 28),
        cv2.FONT_HERSHEY_SIMPLEX,
        0.75,
        color,
        2,
        cv2.LINE_AA,
    )
    return tile


def _rows_with_padding(tiles: list[np.ndarray], columns: int) -> list[list[np.ndarray]]:
    rows: list[list[np.ndarray]] = []
    blank = np.zeros_like(tiles[0])
    for idx in range(0, len(tiles), columns):
        row = tiles[idx : idx + columns]
        while len(row) < columns:
            row.append(blank.copy())
        rows.append(row)
    return rows
