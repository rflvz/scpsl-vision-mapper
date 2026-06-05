"""CLI entrypoint: live graph pipeline (DNT-487). Thin layer — no logic here."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the live mapping pipeline.")
    parser.add_argument("--config", default="configs/pipeline.yaml")
    args = parser.parse_args()

    # TODO(DNT-487): load PipelineSettings and call pipeline.runner.run.
    raise SystemExit(f"Not implemented yet (DNT-487). Config: {args.config}")


if __name__ == "__main__":
    main()
