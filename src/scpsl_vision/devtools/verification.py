"""Local verification command orchestration.

The project has both Python and C# gates. Keeping the command list in one
testable module avoids copy/paste drift across shells and makes the CLI wrapper
thin.
"""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class VerificationStep:
    """One command in the local verification sequence."""

    name: str
    command: tuple[str, ...]


@dataclass(frozen=True)
class VerificationResult:
    """Result of one verification command."""

    name: str
    command: tuple[str, ...]
    returncode: int


PYTHON_STEPS: tuple[VerificationStep, ...] = (
    VerificationStep("ruff", ("uv", "run", "ruff", "check", ".")),
    VerificationStep("mypy", ("uv", "run", "mypy", "src")),
    VerificationStep("pytest", ("uv", "run", "pytest", "-q")),
)

C_SHARP_STEPS: tuple[VerificationStep, ...] = (
    VerificationStep(
        "ScpslVisionLogger",
        ("dotnet", "build", "plugin/ScpslVisionLogger/ScpslVisionLogger.csproj"),
    ),
    VerificationStep(
        "ScpslCaptureMode",
        ("dotnet", "build", "plugin/ScpslCaptureMode/ScpslCaptureMode.csproj"),
    ),
)


def verification_steps(include_dotnet: bool = True) -> tuple[VerificationStep, ...]:
    """Return the ordered project verification steps."""
    return PYTHON_STEPS + (C_SHARP_STEPS if include_dotnet else ())


def run_verification(
    repo_root: Path,
    *,
    include_dotnet: bool = True,
) -> list[VerificationResult]:
    """Run verification steps, stopping at the first failing command."""
    results: list[VerificationResult] = []
    for step in verification_steps(include_dotnet=include_dotnet):
        completed = subprocess.run(step.command, cwd=repo_root, check=False)
        result = VerificationResult(
            name=step.name,
            command=step.command,
            returncode=completed.returncode,
        )
        results.append(result)
        if completed.returncode != 0:
            break
    return results
