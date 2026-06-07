"""Integration-shaped tests for domain-gap measure() without ML deps."""

from __future__ import annotations

import json
from pathlib import Path

from scpsl_vision.config.settings import EvaluationSettings
from scpsl_vision.evaluation.domain_gap import measure


def test_measure_reads_predictions_excludes_dark_and_persists_report(tmp_path: Path) -> None:
    predictions = [
        {"true_label": "LczStraight", "predicted_label": "LczStraight", "clip_id": "a"},
        {"true_label": "LczStraight", "predicted_label": "LczCurve", "clip_id": "a"},
        {"true_label": "LczCurve", "predicted_label": "LczCurve", "clip_id": "b"},
        {"true_label": "LczCurve", "predicted_label": "LczCurve", "clip_id": "b"},
        {"true_label": "LczCurve", "predicted_label": "LczCurve", "dark": True},
    ]
    predictions_path = tmp_path / "predictions.json"
    predictions_path.write_text(json.dumps(predictions), encoding="utf-8")
    report_path = tmp_path / "report.json"

    report = measure(
        str(tmp_path),
        {"per_class_recall": {"LczStraight": 0.9, "LczCurve": 1.0}},
        EvaluationSettings(min_samples_per_class=2, report_output_path=report_path),
    )

    assert report.dark_frames_excluded == 1
    assert report.clips_evaluated == 2
    assert report.per_class_error == {"LczCurve": 0.0, "LczStraight": 0.5}
    assert report.recall_delta["LczStraight"] == -0.4
    assert report.siamese_recommended is True
    assert json.loads(report_path.read_text(encoding="utf-8"))["dark_frames_excluded"] == 1
