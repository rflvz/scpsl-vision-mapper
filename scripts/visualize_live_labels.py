"""Capture 9 currently visible frames that match server ticks within tolerance.

This is a visual QA utility, not a trainer. It filters out frames whose nearest
server tick is outside ``capture.sync_tolerance_ms`` and writes a contact sheet
with ``RoomType`` + synchronization delta in milliseconds.
"""

from __future__ import annotations

import argparse
import time
from pathlib import Path

from scpsl_vision.capture.log_reader import read_log
from scpsl_vision.capture.screen_grabber import grab_frames
from scpsl_vision.capture.synchronizer import synchronize
from scpsl_vision.capture.window_capture import find_window_for_process, try_focus_window
from scpsl_vision.config.settings import CaptureSettings, load_yaml
from scpsl_vision.dataset.visualization import make_labeled_contact_sheet


def main() -> None:
    parser = argparse.ArgumentParser(description="Visualize 9 good labeled live frames.")
    parser.add_argument("--config", default="configs/capture.yaml")
    parser.add_argument("--out", default="data/runs/label_check/contact_sheet.jpg")
    parser.add_argument("--samples", type=int, default=9)
    parser.add_argument("--max-frames", type=int, default=300)
    parser.add_argument("--fps", type=int, default=10)
    parser.add_argument(
        "--window-process",
        default="SCPSL",
        help="Windows process name to focus and use as capture bounds (default: SCPSL)",
    )
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = CaptureSettings.from_mapping(raw.get("capture", {}))  # type: ignore[arg-type]

    interval_s = 1.0 / args.fps if args.fps > 0 else 0.0
    capture_region = settings.capture_region

    if args.window_process:
        found = find_window_for_process(args.window_process)
        if found is not None:
            hwnd, capture_region = found
            try_focus_window(hwnd)
            time.sleep(0.5)
            print(
                "Using window bounds: "
                f"left={capture_region.left}, top={capture_region.top}, "
                f"width={capture_region.width}, height={capture_region.height}"
            )
        else:
            print(
                f"WARNING: no visible {args.window_process!r} window found; "
                "falling back to configured monitor/region."
            )

    captured = []
    for frame in grab_frames(
        monitor_index=settings.monitor_index,
        capture_region=capture_region,
        max_frames=args.max_frames,
    ):
        captured.append(frame)
        if interval_s:
            time.sleep(interval_s)

    # Read the log AFTER capture so it includes the ticks emitted during the
    # captured frame window.
    ticks = list(read_log(str(settings.log_path)))

    def captured_frames() -> object:
        yield from captured

    labeled = synchronize(
        captured_frames(),
        ticks,
        tolerance_ms=settings.sync_tolerance_ms,
    )
    written = make_labeled_contact_sheet(
        labeled,
        out_path=Path(args.out),
        sample_count=args.samples,
    )

    if written == 0:
        raise SystemExit(
            "No good frames matched the server log within tolerance. "
            "Make sure SCP:SL is visible on the configured monitor and the server log is live."
        )

    print(f"Wrote {written} labeled samples to {args.out}")


if __name__ == "__main__":
    main()
