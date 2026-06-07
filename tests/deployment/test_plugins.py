"""Tests for EXILED plugin deployment helpers."""

from __future__ import annotations

from pathlib import Path

from scpsl_vision.deployment import plugins


def test_default_plugins_points_to_both_projects(tmp_path: Path) -> None:
    projects = plugins.default_plugins(tmp_path)

    assert [project.name for project in projects] == ["ScpslVisionLogger", "ScpslCaptureMode"]
    assert projects[0].csproj == tmp_path / "plugin" / "ScpslVisionLogger" / (
        "ScpslVisionLogger.csproj"
    )


def test_deploy_plugins_builds_and_copies_outputs(
    tmp_path: Path,
    monkeypatch,  # type: ignore[no-untyped-def]
) -> None:
    repo = tmp_path / "repo"
    target = tmp_path / "plugins"
    for project in plugins.default_plugins(repo):
        output_dir = project.csproj.parent / "bin" / "Debug"
        output_dir.mkdir(parents=True)
        (output_dir / project.dll_name).write_bytes(b"dll")
        project.csproj.write_text("<Project />", encoding="utf-8")

    built: list[Path] = []

    def fake_run(command, cwd, check):  # type: ignore[no-untyped-def]
        built.append(Path(command[-1]))
        return None

    monkeypatch.setattr(plugins.subprocess, "run", fake_run)

    deployments = plugins.deploy_plugins(repo, plugins_dir=target)

    assert [deployment.name for deployment in deployments] == [
        "ScpslVisionLogger",
        "ScpslCaptureMode",
    ]
    assert built == [project.csproj for project in plugins.default_plugins(repo)]
    assert (target / "ScpslVisionLogger.dll").read_bytes() == b"dll"
    assert (target / "ScpslCaptureMode.dll").read_bytes() == b"dll"
