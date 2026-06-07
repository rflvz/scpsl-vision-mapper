"""CLI entrypoint: evaluate classifier (DNT-484). Thin layer — no logic here."""

from __future__ import annotations

import argparse
from pathlib import Path

from scpsl_vision.config.settings import ClassifierSettings, load_yaml
from scpsl_vision.models.classifier.evaluate import evaluate


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate classifier + confusion.")
    parser.add_argument("--config", default="configs/classifier.yaml")
    parser.add_argument("--checkpoint", default=None)
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = ClassifierSettings.from_mapping(raw.get("classifier", {}))  # type: ignore[arg-type]
    checkpoint = (
        Path(args.checkpoint) if args.checkpoint else settings.checkpoint_dir / "classifier.pt"
    )
    metrics = evaluate(str(checkpoint), str(settings.dataset_dir))

    for key, value in metrics.items():
        print(f"{key}: {value}")


if __name__ == "__main__":
    main()
