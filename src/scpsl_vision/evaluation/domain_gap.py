"""Measure the domain gap between local-server and real matches.

DNT-488. The core helpers are deliberately pure: real-match validation is
ultimately a metrics decision, not an ML framework concern.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any

from scpsl_vision.config.settings import EvaluationSettings

Prediction = tuple[str, str]


@dataclass(frozen=True)
class DomainGapReport:
    """Outcome of real-match validation."""

    per_class_error: dict[str, float]
    recall_delta: dict[str, float]
    dark_frames_excluded: int
    insufficient_samples: list[str]
    clips_evaluated: int
    siamese_recommended: bool
    coverage_warning: bool = field(init=False)

    def __post_init__(self) -> None:
        object.__setattr__(self, "coverage_warning", len(self.insufficient_samples) > 3)


def measure(
    real_match_runs: str,
    baseline_metrics: dict[str, object],
    settings: EvaluationSettings | None = None,
) -> DomainGapReport:
    """Compare real-match predictions to the baseline and persist a report.

    ``real_match_runs`` can point at either a JSON file or a directory
    containing ``predictions.json``. The JSON contract is intentionally simple:

    ``[{"true_label": "LczStraight", "predicted_label": "LczCurve", "dark": false}, ...]``

    Dark entries are excluded before recall/error computation because blackout
    frames are a known non-visual failure mode, not a room-identity signal.
    """
    active_settings = settings or EvaluationSettings()
    predictions, dark_frames_excluded, clips_evaluated = _load_predictions(Path(real_match_runs))
    recall, insufficient, counts = _compute_per_class_recall(
        predictions,
        active_settings.min_samples_per_class,
    )
    recall_delta = _compute_recall_delta(recall, baseline_metrics)
    per_class_error = {
        class_name: 1.0 - class_recall for class_name, class_recall in recall.items()
    }
    insufficient_samples = sorted(
        set(insufficient)
        | set(_find_insufficient_classes(counts, active_settings.min_samples_per_class))
    )
    siamese_recommended = _should_recommend_siamese(
        per_class_error,
        recall_delta,
        active_settings,
    )
    report = DomainGapReport(
        per_class_error=per_class_error,
        recall_delta=recall_delta,
        dark_frames_excluded=dark_frames_excluded,
        insufficient_samples=insufficient_samples,
        clips_evaluated=clips_evaluated,
        siamese_recommended=siamese_recommended,
    )
    _persist_report(report, active_settings.report_output_path)
    return report


def _should_recommend_siamese(
    per_class_error: dict[str, float],
    recall_delta: dict[str, float],
    settings: EvaluationSettings,
) -> bool:
    """Return whether the base classifier's real-match gap justifies siamese fallback."""
    if not per_class_error:
        return True
    if any(error > settings.siamese_class_threshold for error in per_class_error.values()):
        return True
    mean_error = sum(per_class_error.values()) / len(per_class_error)
    if mean_error > settings.siamese_overall_threshold:
        return True
    for corridor in ("LczStraight", "LczCurve"):
        if abs(recall_delta.get(corridor, 0.0)) > settings.corridor_confusion_threshold:
            return True
    return False


def _compute_per_class_recall(
    predictions: list[Prediction],
    min_samples_per_class: int,
) -> tuple[dict[str, float], list[str], dict[str, int]]:
    """Compute recall per class, excluding classes below the sample floor."""
    totals: Counter[str] = Counter()
    correct: Counter[str] = Counter()
    for true_label, predicted_label in predictions:
        totals[true_label] += 1
        if true_label == predicted_label:
            correct[true_label] += 1

    recalls: dict[str, float] = {}
    insufficient: list[str] = []
    for class_name in sorted(totals):
        count = totals[class_name]
        if count < min_samples_per_class:
            insufficient.append(class_name)
            continue
        recalls[class_name] = correct[class_name] / count

    return recalls, insufficient, dict(totals)


def _compute_recall_delta(
    real_recall: dict[str, float],
    baseline_metrics: dict[str, object],
) -> dict[str, float]:
    """Return ``real_recall - baseline_recall`` for classes present in both."""
    baseline = _extract_baseline_recall(baseline_metrics)
    return {
        class_name: recall - baseline[class_name]
        for class_name, recall in real_recall.items()
        if class_name in baseline
    }


def _find_insufficient_classes(
    counts: dict[str, int],
    min_samples_per_class: int,
) -> list[str]:
    """Return sorted class names with too few real-match samples."""
    return sorted(
        class_name for class_name, count in counts.items() if count < min_samples_per_class
    )


def _extract_baseline_recall(baseline_metrics: dict[str, object]) -> dict[str, float]:
    raw_per_class_recall = baseline_metrics.get("per_class_recall")
    if isinstance(raw_per_class_recall, dict):
        return {str(k): float(v) for k, v in raw_per_class_recall.items()}

    raw_per_class = baseline_metrics.get("per_class")
    if isinstance(raw_per_class, dict):
        result: dict[str, float] = {}
        for class_name, metrics in raw_per_class.items():
            if isinstance(metrics, dict) and "recall" in metrics:
                result[str(class_name)] = float(metrics["recall"])
        return result

    return {}


def _load_predictions(path: Path) -> tuple[list[Prediction], int, int]:
    source = path / "predictions.json" if path.is_dir() else path
    with open(source, encoding="utf-8") as fh:
        raw = json.load(fh)
    if not isinstance(raw, list):
        raise ValueError("predictions JSON must be a list")

    predictions: list[Prediction] = []
    dark_frames_excluded = 0
    clips: set[str] = set()
    for item in raw:
        if not isinstance(item, dict):
            raise ValueError("each prediction entry must be an object")
        typed = dict[str, Any](item)
        if bool(typed.get("dark", False)):
            dark_frames_excluded += 1
            continue
        true_label = str(typed["true_label"])
        predicted_label = str(typed["predicted_label"])
        predictions.append((true_label, predicted_label))
        if "clip_id" in typed:
            clips.add(str(typed["clip_id"]))

    return predictions, dark_frames_excluded, len(clips) if clips else 1


def _persist_report(report: DomainGapReport, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(asdict(report), fh, indent=2, sort_keys=True)
