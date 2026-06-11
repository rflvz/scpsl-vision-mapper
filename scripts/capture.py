"""CLI entrypoint: synchronized capture + dataset collection (DNT-480/DNT-482).

Thin layer — parses args, loads config, delegates to ``src/``. No logic here.
"""

from __future__ import annotations

import argparse

from scpsl_vision.capture.collection import run_collection, run_spike
from scpsl_vision.config.settings import CaptureSettings, DatasetSettings, load_yaml


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture + label SCP:SL frames.")
    parser.add_argument("--config", default="configs/capture.yaml")
    parser.add_argument(
        "--spike",
        action="store_true",
        help="run the T-021 sync-validation gate instead of collecting",
    )
    parser.add_argument(
        "--duration",
        type=int,
        default=300,
        help="capture window in seconds (default: 300)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=20,
        help="capture rate cap; 0 = uncapped (default: 20)",
    )
    parser.add_argument(
        "--batch-seconds",
        type=int,
        default=10,
        help="collection batch size in seconds before syncing/writing (default: 10)",
    )
    parser.add_argument(
        "--window-process",
        default="SCPSL",
        help="Windows process name to focus and use as capture bounds (default: SCPSL)",
    )
    parser.add_argument(
        "--until-complete",
        action="store_true",
        help=(
            "collect until every clean class reaches dataset.min_frames_per_class; "
            "--duration is ignored in this mode"
        ),
    )
    parser.add_argument(
        "--capture-backend",
        choices=("mss", "wgc"),
        default=None,
        help="capture backend: mss = visible desktop pixels, wgc = Windows Graphics Capture",
    )
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = CaptureSettings.from_mapping(raw.get("capture", {}))  # type: ignore[arg-type]
    if args.capture_backend is not None:
        settings = CaptureSettings(
            sync_tolerance_ms=settings.sync_tolerance_ms,
            output_dir=settings.output_dir,
            monitor_index=settings.monitor_index,
            log_path=settings.log_path,
            spike_p99_threshold_ms=settings.spike_p99_threshold_ms,
            capture_region=settings.capture_region,
            capture_backend=args.capture_backend,
        )
    dataset_settings = DatasetSettings.from_mapping(raw.get("dataset", {}))  # type: ignore[arg-type]

    if args.spike:
        raise SystemExit(run_spike(settings, args.duration, args.fps, args.window_process))

    raise SystemExit(
        run_collection(
            settings,
            dataset_settings,
            args.duration,
            args.fps,
            args.batch_seconds,
            args.window_process,
            until_complete=args.until_complete,
        )
    )


if __name__ == "__main__":
    main()
