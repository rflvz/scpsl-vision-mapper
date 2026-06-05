"""CLI entrypoint: train base classifier (DNT-483). Thin layer — no logic here."""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the base room classifier.")
    parser.add_argument("--config", default="configs/classifier.yaml")
    args = parser.parse_args()

    # TODO(DNT-483): load ClassifierSettings and call models.classifier.train.
    raise SystemExit(f"Not implemented yet (DNT-483). Config: {args.config}")


if __name__ == "__main__":
    main()
