"""CLI entrypoint: dataset cleaning (DNT-481). Thin layer — no logic here."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Clean the captured dataset.")
    parser.add_argument("--config", default="configs/capture.yaml")
    args = parser.parse_args()

    # TODO(DNT-481): load config and run dataset.cleaning over data/raw.
    raise SystemExit(f"Not implemented yet (DNT-481). Config: {args.config}")


if __name__ == "__main__":
    main()
