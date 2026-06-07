"""CLI entrypoint: real-match domain-gap evaluation (DNT-488)."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

from scpsl_vision.config.settings import EvaluationSettings, load_yaml
from scpsl_vision.evaluation.domain_gap import measure


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate real-match domain gap.")
    parser.add_argument("--config", default="configs/evaluation.yaml")
    parser.add_argument("--real-match-runs", required=True)
    parser.add_argument("--baseline-metrics", required=True)
    args = parser.parse_args()

    raw = load_yaml(args.config)
    settings = EvaluationSettings.from_mapping(raw.get("evaluation", {}))  # type: ignore[arg-type]
    baseline_metrics = json.loads(Path(args.baseline_metrics).read_text(encoding="utf-8"))
    report = measure(args.real_match_runs, baseline_metrics, settings)

    print(json.dumps(report.__dict__, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
