"""Readiness checks before capture or dataset collection.

These checks are intentionally non-destructive. They answer the practical
question: "Can I start SCP:SL capture now, or what is missing?"
"""

from __future__ import annotations

from dataclasses import dataclass
from enum import StrEnum
from pathlib import Path

from scpsl_vision.config.settings import CaptureSettings, DatasetSettings, load_yaml
from scpsl_vision.dataset.stats import class_counts
from scpsl_vision.deployment.plugins import default_exiled_plugins_dir, default_plugins


class CheckStatus(StrEnum):
    """Readiness check status."""

    PASS = "PASS"
    WARN = "WARN"
    FAIL = "FAIL"


@dataclass(frozen=True)
class ReadinessCheck:
    """One preflight check result."""

    name: str
    status: CheckStatus
    message: str


def run_capture_readiness(
    repo_root: Path,
    *,
    config_path: Path | None = None,
    plugins_dir: Path | None = None,
    require_log: bool = False,
    require_plugins: bool = False,
) -> list[ReadinessCheck]:
    """Run non-destructive readiness checks for a capture session."""
    capture_config = config_path or repo_root / "configs" / "capture.yaml"
    checks: list[ReadinessCheck] = []

    try:
        raw = load_yaml(capture_config)
        capture = CaptureSettings.from_mapping(raw.get("capture", {}))  # type: ignore[arg-type]
        dataset = DatasetSettings.from_mapping(raw.get("dataset", {}))  # type: ignore[arg-type]
        checks.append(
            ReadinessCheck(
                name="capture-config",
                status=CheckStatus.PASS,
                message=f"loaded {capture_config}",
            )
        )
    except Exception as exc:
        return [
            ReadinessCheck(
                name="capture-config",
                status=CheckStatus.FAIL,
                message=f"could not load {capture_config}: {exc}",
            )
        ]

    checks.append(_check_log_path(capture.log_path, require=require_log))
    checks.extend(_check_dataset(dataset))
    checks.extend(_check_plugins(repo_root, plugins_dir, require=require_plugins))
    return checks


def has_failures(checks: list[ReadinessCheck]) -> bool:
    """Return whether any readiness check failed."""
    return any(check.status is CheckStatus.FAIL for check in checks)


def _check_log_path(path: Path, *, require: bool) -> ReadinessCheck:
    if path.is_file() and path.stat().st_size > 0:
        return ReadinessCheck("server-log", CheckStatus.PASS, f"log exists: {path}")
    status = CheckStatus.FAIL if require else CheckStatus.WARN
    return ReadinessCheck(
        "server-log",
        status,
        f"log missing or empty: {path}. Start server + ScpslVisionLogger before capture.",
    )


def _check_dataset(settings: DatasetSettings) -> list[ReadinessCheck]:
    if not settings.dataset_dir.exists():
        return [
            ReadinessCheck(
                "dataset-dir",
                CheckStatus.WARN,
                f"dataset directory does not exist yet: {settings.dataset_dir}",
            )
        ]

    counts = {
        room_type.value: count for room_type, count in class_counts(settings.dataset_dir).items()
    }
    under_min = {
        class_name: count
        for class_name, count in counts.items()
        if count < settings.min_frames_per_class
    }
    if under_min:
        return [
            ReadinessCheck(
                "dataset-balance",
                CheckStatus.WARN,
                f"{len(under_min)} classes below {settings.min_frames_per_class} frames",
            )
        ]
    return [
        ReadinessCheck(
            "dataset-balance",
            CheckStatus.PASS,
            f"all classes have >= {settings.min_frames_per_class} frames",
        )
    ]


def _check_plugins(
    repo_root: Path,
    plugins_dir: Path | None,
    *,
    require: bool,
) -> list[ReadinessCheck]:
    target_dir = plugins_dir or default_exiled_plugins_dir()
    checks: list[ReadinessCheck] = []
    for plugin in default_plugins(repo_root):
        deployed = target_dir / plugin.dll_name
        if deployed.is_file():
            checks.append(
                ReadinessCheck(
                    f"{plugin.name}-deployed",
                    CheckStatus.PASS,
                    f"deployed DLL exists: {deployed}",
                )
            )
        else:
            checks.append(
                ReadinessCheck(
                    f"{plugin.name}-deployed",
                    CheckStatus.FAIL if require else CheckStatus.WARN,
                    f"missing deployed DLL: {deployed}. Run scripts/deploy_plugins.py.",
                )
            )
    return checks
