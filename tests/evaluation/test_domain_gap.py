"""Pure tests for domain-gap decision and aggregation helpers (DNT-488)."""

from __future__ import annotations

import json
from dataclasses import asdict

from scpsl_vision.config.settings import EvaluationSettings
from scpsl_vision.evaluation.domain_gap import (
    DomainGapReport,
    _compute_per_class_recall,
    _compute_recall_delta,
    _find_insufficient_classes,
    _should_recommend_siamese,
)


def test_should_not_recommend_when_all_thresholds_are_ok() -> None:
    settings = EvaluationSettings()

    assert (
        _should_recommend_siamese(
            {"LczStraight": 0.10, "LczCurve": 0.10},
            {"LczStraight": -0.10, "LczCurve": -0.10},
            settings,
        )
        is False
    )


def test_should_recommend_when_any_class_error_exceeds_threshold() -> None:
    settings = EvaluationSettings(siamese_class_threshold=0.25)

    assert _should_recommend_siamese({"LczStraight": 0.30}, {}, settings) is True


def test_should_recommend_when_mean_error_exceeds_threshold() -> None:
    settings = EvaluationSettings(siamese_overall_threshold=0.15)

    assert _should_recommend_siamese(
        {"A": 0.16, "B": 0.16},
        {},
        settings,
    )


def test_should_recommend_on_abs_corridor_delta() -> None:
    settings = EvaluationSettings(corridor_confusion_threshold=0.20)

    assert _should_recommend_siamese({}, {"LczCurve": -0.30}, settings) is True


def test_empty_per_class_error_recommends_conservatively() -> None:
    assert _should_recommend_siamese({}, {}, EvaluationSettings()) is True


def test_compute_per_class_recall_and_insufficient_samples() -> None:
    recall, insufficient, counts = _compute_per_class_recall(
        [
            ("A", "A"),
            ("A", "B"),
            ("B", "B"),
        ],
        min_samples_per_class=2,
    )

    assert recall == {"A": 0.5}
    assert insufficient == ["B"]
    assert counts == {"A": 2, "B": 1}


def test_compute_recall_delta_supports_nested_baseline_metrics() -> None:
    delta = _compute_recall_delta(
        {"A": 0.6},
        {"per_class": {"A": {"recall": 0.9}}},
    )

    assert delta == {"A": -0.30000000000000004}


def test_find_insufficient_classes() -> None:
    assert _find_insufficient_classes({"A": 3, "B": 10}, min_samples_per_class=5) == ["A"]


def test_domain_gap_report_is_json_serializable_and_coverage_warning() -> None:
    report = DomainGapReport(
        per_class_error={"A": 0.1},
        recall_delta={"A": -0.2},
        dark_frames_excluded=3,
        insufficient_samples=["A", "B", "C", "D"],
        clips_evaluated=2,
        siamese_recommended=True,
    )

    encoded = json.dumps(asdict(report))

    assert json.loads(encoded)["coverage_warning"] is True
