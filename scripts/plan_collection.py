"""CLI entrypoint: plan targeted dataset collection."""

from __future__ import annotations

import argparse

from scpsl_vision.config.settings import DatasetSettings, load_yaml
from scpsl_vision.dataset.collection_plan import estimate_capture_minutes, plan_collection


def main() -> None:
    parser = argparse.ArgumentParser(description="Plan targeted LCZ dataset collection.")
    parser.add_argument("--config", default="configs/capture.yaml")
    parser.add_argument(
        "--usable-fps",
        type=float,
        default=4.0,
        help="estimated clean usable frames per second after filtering (default: 4)",
    )
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = DatasetSettings.from_mapping(raw.get("dataset", {}))  # type: ignore[arg-type]
    needs = plan_collection(
        settings.dataset_dir,
        target_per_class=settings.min_frames_per_class,
    )
    if not needs:
        print("Dataset target reached for every modeled class.")
        return

    minutes = estimate_capture_minutes(needs, usable_fps=args.usable_fps)
    print(
        f"Need {sum(need.missing for need in needs)} more usable frames "
        f"(~{minutes:.1f} min at {args.usable_fps:g} usable fps)."
    )
    for index, need in enumerate(needs, start=1):
        print(
            f"{index:02d}. {need.room_type.value}: "
            f"{need.current}/{need.target} missing={need.missing} — {need.hint}"
        )


if __name__ == "__main__":
    main()
