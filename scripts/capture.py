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
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = CaptureSettings.from_mapping(raw.get("capture", {}))  # type: ignore[arg-type]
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
        )
    )


if __name__ == "__main__":
    main()
