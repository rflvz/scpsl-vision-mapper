"""CLI entrypoint: train base classifier (DNT-483). Thin layer — no logic here."""

from __future__ import annotations

import argparse

from scpsl_vision.config.settings import ClassifierSettings, load_yaml
from scpsl_vision.models.classifier.train import train


def main() -> None:
    parser = argparse.ArgumentParser(description="Train the base room classifier.")
    parser.add_argument("--config", default="configs/classifier.yaml")
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = ClassifierSettings.from_mapping(raw.get("classifier", {}))  # type: ignore[arg-type]
    train(settings)


if __name__ == "__main__":
    main()
