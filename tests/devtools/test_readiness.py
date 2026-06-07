"""Tests for capture readiness checks."""

from __future__ import annotations

from pathlib import Path

from scpsl_vision.devtools.readiness import CheckStatus, has_failures, run_capture_readiness


def _write_capture_config(path: Path, log_path: Path, dataset_dir: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "\n".join(
            [
                "capture:",
                f"  log_path: {log_path.as_posix()}",
                "dataset:",
                f"  dataset_dir: {dataset_dir.as_posix()}",
                "  min_frames_per_class: 2",
            ]
        ),
        encoding="utf-8",
    )


def test_readiness_warns_for_missing_log_and_plugins_by_default(tmp_path: Path) -> None:
    config = tmp_path / "configs" / "capture.yaml"
    _write_capture_config(config, tmp_path / "missing.log", tmp_path / "dataset")

    checks = run_capture_readiness(
        tmp_path,
        config_path=config,
        plugins_dir=tmp_path / "plugins",
    )

    assert has_failures(checks) is False
    assert any(check.name == "server-log" and check.status is CheckStatus.WARN for check in checks)
    assert any(
        check.name == "ScpslVisionLogger-deployed" and check.status is CheckStatus.WARN
        for check in checks
    )


def test_readiness_can_require_log_and_plugins(tmp_path: Path) -> None:
    config = tmp_path / "configs" / "capture.yaml"
    _write_capture_config(config, tmp_path / "missing.log", tmp_path / "dataset")

    checks = run_capture_readiness(
        tmp_path,
        config_path=config,
        plugins_dir=tmp_path / "plugins",
        require_log=True,
        require_plugins=True,
    )

    assert has_failures(checks) is True
    assert any(check.name == "server-log" and check.status is CheckStatus.FAIL for check in checks)


def test_readiness_passes_log_and_deployed_plugin_checks(tmp_path: Path) -> None:
    log_path = tmp_path / "server.log"
    log_path.write_text("1|LczStraight|0|0|0|0\n", encoding="utf-8")
    dataset_dir = tmp_path / "dataset"
    config = tmp_path / "configs" / "capture.yaml"
    plugins_dir = tmp_path / "plugins"
    plugins_dir.mkdir()
    (plugins_dir / "ScpslVisionLogger.dll").write_bytes(b"dll")
    (plugins_dir / "ScpslCaptureMode.dll").write_bytes(b"dll")
    _write_capture_config(config, log_path, dataset_dir)

    checks = run_capture_readiness(
        tmp_path,
        config_path=config,
        plugins_dir=plugins_dir,
        require_log=True,
        require_plugins=True,
    )

    assert has_failures(checks) is False
    assert any(check.name == "server-log" and check.status is CheckStatus.PASS for check in checks)
    assert any(
        check.name == "ScpslCaptureMode-deployed" and check.status is CheckStatus.PASS
        for check in checks
    )
