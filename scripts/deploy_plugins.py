"""CLI entrypoint: build and deploy EXILED plugins."""

from __future__ import annotations

import argparse
from pathlib import Path

from scpsl_vision.deployment.plugins import deploy_plugins


def main() -> None:
    parser = argparse.ArgumentParser(description="Build and deploy EXILED plugins.")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--plugins-dir", default=None)
    parser.add_argument("--configuration", default="Debug")
    args = parser.parse_args()

    deployments = deploy_plugins(
        Path(args.repo_root),
        plugins_dir=Path(args.plugins_dir) if args.plugins_dir else None,
        configuration=args.configuration,
    )
    for deployment in deployments:
        print(f"{deployment.name}: {deployment.source} -> {deployment.destination}")


if __name__ == "__main__":
    main()
