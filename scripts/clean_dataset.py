"""CLI entrypoint: dataset validation (DNT-482). Thin layer — no logic here."""

from __future__ import annotations

import argparse

from scpsl_vision.config.settings import DatasetSettings, load_yaml
from scpsl_vision.dataset.stats import validate_balance


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate the captured ImageFolder dataset.")
    parser.add_argument("--config", default="configs/capture.yaml")
    parser.add_argument(
        "--fail-under-min",
        action="store_true",
        help="exit non-zero when any class is below dataset.min_frames_per_class",
    )
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = DatasetSettings.from_mapping(raw.get("dataset", {}))  # type: ignore[arg-type]
    counts = validate_balance(settings.dataset_dir, settings.min_frames_per_class)

    for class_name, count in sorted(counts.items()):
        print(f"{class_name}: {count}")

    has_under_min = any(count < settings.min_frames_per_class for count in counts.values())
    if args.fail_under_min and has_under_min:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
