"""Tests for dataset/builder.build_dataset — DNT-481/482.

Uses pytest's tmp_path fixture; no game server or live capture needed.
Synthetic numpy arrays are used for frame images.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np

from scpsl_vision.capture.screen_grabber import CapturedFrame
from scpsl_vision.capture.synchronizer import LabeledFrame
from scpsl_vision.config.settings import DatasetSettings
from scpsl_vision.dataset.builder import build_dataset
from scpsl_vision.domain.room_type import RoomType

# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

STRAIGHT = RoomType.LCZ_STRAIGHT
CURVE = RoomType.LCZ_CURVE

DEFAULT_SETTINGS = DatasetSettings(
    blur_laplacian_threshold=100.0,
    noisy_laplacian_min_threshold=10.0,
    drop_transition_frames=True,
    dark_frame_threshold=10.0,
    min_frames_per_class=200,
)


def make_bright_bgr() -> object:
    """Return a bright, in-focus BGR image that passes all filters."""
    rng = np.random.default_rng(42)
    return rng.integers(128, 256, (64, 64, 3), dtype=np.uint8)


def make_dark_bgr() -> object:
    """Return a near-black image that fails the dark-frame filter."""
    return np.zeros((64, 64, 3), dtype=np.uint8)


def make_solid_bgr(value: int = 128) -> object:
    """Return a solid-color image that fails the blur filter."""
    return np.full((64, 64, 3), value, dtype=np.uint8)


def make_labeled_frame(
    image: object,
    room: RoomType = STRAIGHT,
    is_transition: bool = False,
    ts: int = 1000,
) -> LabeledFrame:
    """Wrap a numpy image in a LabeledFrame."""
    captured = CapturedFrame(timestamp_ms=ts, image=image)
    return LabeledFrame(frame=captured, room_type=room, is_transition=is_transition)


# ---------------------------------------------------------------------------
# T-008 tests (RED phase)
# ---------------------------------------------------------------------------


def test_clean_frame_is_written_to_correct_class_dir(tmp_path: Path) -> None:
    """A clean frame (not dark, not blurry, not transition) is written under room_type dir."""
    frame = make_labeled_frame(make_bright_bgr(), room=STRAIGHT)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    class_dir = tmp_path / STRAIGHT.value
    files = list(class_dir.glob("*.jpg"))
    assert len(files) == 1
    assert stats.written == 1
    assert stats.dark_dropped == 0
    assert stats.blurry_dropped == 0
    assert stats.transition_dropped == 0


def test_dark_frame_is_not_written_and_counted(tmp_path: Path) -> None:
    """A dark frame (mean < threshold) is dropped and counted in dark_dropped."""
    frame = make_labeled_frame(make_dark_bgr(), room=STRAIGHT)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    class_dir = tmp_path / STRAIGHT.value
    assert not class_dir.exists() or len(list(class_dir.glob("*.jpg"))) == 0
    assert stats.dark_dropped == 1
    assert stats.written == 0


def test_blurry_frame_is_not_written_and_counted(tmp_path: Path) -> None:
    """A truly unusable low-detail frame is dropped and counted in blurry_dropped."""
    frame = make_labeled_frame(make_solid_bgr(), room=STRAIGHT)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    class_dir = tmp_path / STRAIGHT.value
    assert not class_dir.exists() or len(list(class_dir.glob("*.jpg"))) == 0
    assert stats.blurry_dropped == 1
    assert stats.noisy_written == 0
    assert stats.written == 0


def test_low_detail_frame_above_minimum_is_written_to_noisy_dataset(tmp_path: Path) -> None:
    """A frame below the clean threshold but above the hard minimum is kept as labeled noisy."""
    noisy_dir = tmp_path / "dataset_noisy"
    settings = DatasetSettings(
        blur_laplacian_threshold=100.0,
        noisy_laplacian_min_threshold=-1.0,
        drop_transition_frames=True,
        dataset_dir=tmp_path,
        noisy_dataset_dir=noisy_dir,
        dark_frame_threshold=10.0,
        min_frames_per_class=200,
    )
    frame = make_labeled_frame(make_solid_bgr(128), room=STRAIGHT)

    stats = build_dataset([frame], tmp_path, settings)

    assert list((tmp_path / STRAIGHT.value).glob("*.jpg")) == []
    assert len(list((noisy_dir / STRAIGHT.value).glob("*.jpg"))) == 1
    assert stats.written == 0
    assert stats.noisy_written == 1
    assert stats.blurry_dropped == 0


def test_low_detail_frame_below_noisy_minimum_is_dropped(tmp_path: Path) -> None:
    """The noisy dataset still has a hard floor for truly horrible frames."""
    noisy_dir = tmp_path / "dataset_noisy"
    settings = DatasetSettings(
        blur_laplacian_threshold=100.0,
        noisy_laplacian_min_threshold=1.0,
        drop_transition_frames=True,
        dataset_dir=tmp_path,
        noisy_dataset_dir=noisy_dir,
        dark_frame_threshold=10.0,
        min_frames_per_class=200,
    )
    frame = make_labeled_frame(make_solid_bgr(128), room=STRAIGHT)

    stats = build_dataset([frame], tmp_path, settings)

    assert not (tmp_path / STRAIGHT.value).exists()
    assert not noisy_dir.exists()
    assert stats.written == 0
    assert stats.noisy_written == 0
    assert stats.blurry_dropped == 1


def test_stats_report_matched_clean_noisy_and_unusable_counts_by_class(
    tmp_path: Path,
) -> None:
    """Batch stats expose labels by class so capture logs can be audited live."""
    noisy_dir = tmp_path / "dataset_noisy"
    settings = DatasetSettings(
        blur_laplacian_threshold=100.0,
        noisy_laplacian_min_threshold=-1.0,
        drop_transition_frames=True,
        dataset_dir=tmp_path,
        noisy_dataset_dir=noisy_dir,
        dark_frame_threshold=10.0,
        min_frames_per_class=200,
    )
    frames = [
        make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=1),
        make_labeled_frame(make_solid_bgr(128), room=CURVE, ts=2),
        make_labeled_frame(make_solid_bgr(128), room=CURVE, ts=3),
    ]

    stats = build_dataset(frames, tmp_path, settings)

    assert stats.matched_by_class == {STRAIGHT.value: 1, CURVE.value: 2}
    assert stats.clean_by_class == {STRAIGHT.value: 1}
    assert stats.noisy_by_class == {CURVE.value: 2}
    assert stats.unusable_by_class == {}


def test_transition_frame_is_not_written_and_counted(tmp_path: Path) -> None:
    """A transition frame (is_transition=True) is dropped and counted."""
    # Even a bright, sharp image must be dropped if it is a transition.
    frame = make_labeled_frame(make_bright_bgr(), room=STRAIGHT, is_transition=True)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    class_dir = tmp_path / STRAIGHT.value
    assert not class_dir.exists() or len(list(class_dir.glob("*.jpg"))) == 0
    assert stats.transition_dropped == 1
    assert stats.written == 0


def test_transition_frame_is_written_when_transition_drop_disabled(tmp_path: Path) -> None:
    """A transition frame is kept when DatasetSettings.drop_transition_frames is disabled."""
    settings = DatasetSettings(
        blur_laplacian_threshold=100.0,
        noisy_laplacian_min_threshold=10.0,
        drop_transition_frames=False,
        dark_frame_threshold=10.0,
        min_frames_per_class=200,
    )
    frame = make_labeled_frame(make_bright_bgr(), room=STRAIGHT, is_transition=True)

    stats = build_dataset([frame], tmp_path, settings)

    assert stats.transition_dropped == 0
    assert stats.written == 1
    assert len(list((tmp_path / STRAIGHT.value).glob("*.jpg"))) == 1


def test_filter_order_dark_before_blur(tmp_path: Path) -> None:
    """Dark check runs before blur check for non-transition frames.

    A zero-filled image has Laplacian variance ≈ 0 — it would fail the blur filter too,
    but the dark guard runs first so the frame must land in dark_dropped only.
    This covers the dark→blur segment of the transition→dark→blur order.
    """
    # Not a transition frame — dark guard is the first applicable filter.
    frame = make_labeled_frame(make_dark_bgr(), room=STRAIGHT)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    assert stats.dark_dropped == 1
    assert stats.blurry_dropped == 0
    assert stats.transition_dropped == 0


def test_transition_dropped_unconditionally_even_if_sharp(tmp_path: Path) -> None:
    """Transition drop is unconditional — a sharp, bright transition frame is still dropped."""
    frame = make_labeled_frame(make_bright_bgr(), room=STRAIGHT, is_transition=True)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    assert stats.transition_dropped == 1
    assert stats.written == 0


def test_filename_format_is_zero_padded_5_digits(tmp_path: Path) -> None:
    """Frame filenames are ``frame_NNNNN.jpg`` with 5-digit zero-padded indices."""
    frames = [make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=i) for i in range(3)]
    build_dataset(frames, tmp_path, DEFAULT_SETTINGS)
    class_dir = tmp_path / STRAIGHT.value
    names = sorted(f.name for f in class_dir.glob("*.jpg"))
    assert names == ["frame_00001.jpg", "frame_00002.jpg", "frame_00003.jpg"]


def test_per_class_counter_increments_correctly(tmp_path: Path) -> None:
    """Multiple frames for the same class each get their own sequential filename."""
    frames = [
        make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=1),
        make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=2),
        make_labeled_frame(make_bright_bgr(), room=CURVE, ts=3),
    ]
    stats = build_dataset(frames, tmp_path, DEFAULT_SETTINGS)
    straight_files = list((tmp_path / STRAIGHT.value).glob("*.jpg"))
    curve_files = list((tmp_path / CURVE.value).glob("*.jpg"))
    assert len(straight_files) == 2
    assert len(curve_files) == 1
    assert stats.written == 3


def test_existing_class_files_are_not_overwritten(tmp_path: Path) -> None:
    """A second build continues numbering after existing class files."""
    first = make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=1)
    second = make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=2)

    build_dataset([first], tmp_path, DEFAULT_SETTINGS)
    build_dataset([second], tmp_path, DEFAULT_SETTINGS)

    names = sorted(f.name for f in (tmp_path / STRAIGHT.value).glob("*.jpg"))
    assert names == ["frame_00001.jpg", "frame_00002.jpg"]


def test_written_jpeg_is_valid_image(tmp_path: Path) -> None:
    """The written file is a valid JPEG readable by PIL."""
    from PIL import Image  # type: ignore[import-untyped]

    frame = make_labeled_frame(make_bright_bgr(), room=STRAIGHT)
    build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    jpg_file = next((tmp_path / STRAIGHT.value).glob("*.jpg"))
    img = Image.open(jpg_file)
    assert img.format == "JPEG"


def test_total_count_equals_all_frames(tmp_path: Path) -> None:
    """CleaningStats.total equals the number of frames passed in."""
    frames = [
        make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=1),   # written
        make_labeled_frame(make_dark_bgr(), room=CURVE, ts=2),          # dark
        make_labeled_frame(make_solid_bgr(), room=STRAIGHT, ts=3),      # blurry
        make_labeled_frame(make_bright_bgr(), room=STRAIGHT, ts=4, is_transition=True),  # trans
    ]
    stats = build_dataset(frames, tmp_path, DEFAULT_SETTINGS)
    assert stats.total == 4
    assert stats.dark_dropped == 1
    assert stats.blurry_dropped == 1
    assert stats.transition_dropped == 1
    assert stats.written == 1


# ---------------------------------------------------------------------------
# Filter-order tests: transition → dark → blur  (FR-481-2 + FR-481-4)
# ---------------------------------------------------------------------------


def test_blurry_transition_frame_counts_as_transition_not_blurry(tmp_path: Path) -> None:
    """A frame that is BOTH blurry AND a transition must be counted in transition_dropped.

    FR-481-2 guarantees the transition drop is unconditional regardless of blur score.
    This requires the transition check to run BEFORE the blur check so that the
    attribution is always correct.
    """
    # solid-color image: Laplacian variance ≈ 0  → would fail blur check too
    frame = make_labeled_frame(make_solid_bgr(), room=STRAIGHT, is_transition=True)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    assert stats.transition_dropped == 1, "blurry+transition must count as transition_dropped"
    assert stats.blurry_dropped == 0, "blurry_dropped must be 0 — transition check ran first"
    assert stats.written == 0


def test_dark_transition_frame_counts_as_transition_not_dark(tmp_path: Path) -> None:
    """A frame that is BOTH dark AND a transition must be counted in transition_dropped.

    Transition is checked first; dark check must never fire for a transition frame.
    """
    frame = make_labeled_frame(make_dark_bgr(), room=STRAIGHT, is_transition=True)
    stats = build_dataset([frame], tmp_path, DEFAULT_SETTINGS)
    assert stats.transition_dropped == 1, "dark+transition must count as transition_dropped"
    assert stats.dark_dropped == 0, "dark_dropped must be 0 — transition check ran first"
    assert stats.written == 0


def test_filter_order_transition_before_dark_before_blur(tmp_path: Path) -> None:
    """Filter evaluation order is transition → dark → blur (FR-481-4, updated spec).

    Uses three frames — one per boundary — and verifies only the first applicable
    counter is incremented for each:
      • dark-only frame (not transition)    → dark_dropped=1, transition_dropped=0, blurry=0
      • blurry-only frame (not transition, not dark) → blurry_dropped=1, others=0
      • transition frame (blurry+dark)      → transition_dropped=1, others=0
    """
    dark_frame = make_labeled_frame(make_dark_bgr(), room=STRAIGHT, ts=1)
    blurry_frame = make_labeled_frame(make_solid_bgr(128), room=STRAIGHT, ts=2)
    transition_frame = make_labeled_frame(make_dark_bgr(), room=STRAIGHT, ts=3, is_transition=True)

    stats = build_dataset(
        [dark_frame, blurry_frame, transition_frame], tmp_path, DEFAULT_SETTINGS
    )
    assert stats.dark_dropped == 1
    assert stats.blurry_dropped == 1
    assert stats.transition_dropped == 1
    assert stats.written == 0
