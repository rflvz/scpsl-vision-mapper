"""CLI entrypoint: evaluate classifier (DNT-484). Thin layer — no logic here."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate classifier + confusion.")
    parser.add_argument("--config", default="configs/classifier.yaml")
    args = parser.parse_args()

    # TODO(DNT-484): call models.classifier.evaluate and print metrics.
    raise SystemExit(f"Not implemented yet (DNT-484). Config: {args.config}")


if __name__ == "__main__":
    main()
