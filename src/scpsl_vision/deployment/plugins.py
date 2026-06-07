"""Build and deploy local EXILED plugins."""

from __future__ import annotations

import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PluginProject:
    """A C# plugin project and its expected build artifact."""

    name: str
    csproj: Path
    dll_name: str


@dataclass(frozen=True)
class PluginDeployment:
    """Result of one plugin build/copy operation."""

    name: str
    source: Path
    destination: Path


def default_plugins(repo_root: Path) -> tuple[PluginProject, ...]:
    """Return the local plugin projects managed by this repo."""
    return (
        PluginProject(
            name="ScpslVisionLogger",
            csproj=repo_root / "plugin" / "ScpslVisionLogger" / "ScpslVisionLogger.csproj",
            dll_name="ScpslVisionLogger.dll",
        ),
        PluginProject(
            name="ScpslCaptureMode",
            csproj=repo_root / "plugin" / "ScpslCaptureMode" / "ScpslCaptureMode.csproj",
            dll_name="ScpslCaptureMode.dll",
        ),
    )


def default_exiled_plugins_dir() -> Path:
    """Return the default EXILED Plugins directory for the current user."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(appdata) / "EXILED" / "Plugins"
    return Path.home() / "AppData" / "Roaming" / "EXILED" / "Plugins"


def deploy_plugins(
    repo_root: Path,
    *,
    plugins_dir: Path | None = None,
    configuration: str = "Debug",
) -> list[PluginDeployment]:
    """Build both plugin projects and copy their DLLs into the EXILED plugin dir."""
    target_dir = plugins_dir or default_exiled_plugins_dir()
    target_dir.mkdir(parents=True, exist_ok=True)

    deployments: list[PluginDeployment] = []
    for plugin in default_plugins(repo_root):
        subprocess.run(("dotnet", "build", str(plugin.csproj)), cwd=repo_root, check=True)
        source = plugin.csproj.parent / "bin" / configuration / plugin.dll_name
        if not source.is_file():
            raise FileNotFoundError(f"expected build output not found: {source}")
        destination = target_dir / plugin.dll_name
        shutil.copy2(source, destination)
        deployments.append(
            PluginDeployment(
                name=plugin.name,
                source=source,
                destination=destination,
            )
        )
    return deployments
