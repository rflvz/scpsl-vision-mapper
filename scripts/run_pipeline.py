"""CLI entrypoint: live graph pipeline (DNT-487). Thin layer — no logic here."""

from __future__ import annotations

import argparse

from scpsl_vision.config.settings import PipelineSettings, load_yaml
from scpsl_vision.pipeline.runner import run


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the live mapping pipeline.")
    parser.add_argument("--config", default="configs/pipeline.yaml")
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = PipelineSettings.from_mapping(raw.get("pipeline", {}))  # type: ignore[arg-type]
    run(settings)


if __name__ == "__main__":
    main()
