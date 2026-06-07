"""Tests for local verification orchestration."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace

from scpsl_vision.devtools import verification


def test_verification_steps_can_skip_dotnet() -> None:
    steps = verification.verification_steps(include_dotnet=False)

    assert [step.name for step in steps] == ["ruff", "mypy", "pytest"]


def test_run_verification_stops_on_first_failure(monkeypatch) -> None:  # type: ignore[no-untyped-def]
    calls: list[tuple[str, ...]] = []

    def fake_run(command, cwd, check):  # type: ignore[no-untyped-def]
        calls.append(tuple(command))
        return SimpleNamespace(returncode=1 if len(calls) == 2 else 0)

    monkeypatch.setattr(verification.subprocess, "run", fake_run)

    results = verification.run_verification(Path("."), include_dotnet=True)

    assert [result.name for result in results] == ["ruff", "mypy"]
    assert results[-1].returncode == 1
    assert len(calls) == 2
