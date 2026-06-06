"""Measure the domain gap between local-server and real matches.

DNT-488. Runs the full pipeline on real matches, measures per-class error vs the
local-server baseline, weighs known risks (SCP-079 blackouts, generic corridors,
sync latency), and decides whether the siamese net (Phase 5, DNT-489) is needed.
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class DomainGapReport:
    """Outcome of real-match validation."""

    per_class_error: dict[str, float]
    siamese_recommended: bool


def measure(real_match_runs: str, baseline_metrics: dict[str, object]) -> DomainGapReport:
    """Compare real-match performance to the baseline and recommend next step.

    TODO(DNT-488): implement error measurement + decision rule.
    """
    raise NotImplementedError("DNT-488: implement domain-gap measurement")
