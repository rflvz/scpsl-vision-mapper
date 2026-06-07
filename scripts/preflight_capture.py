"""CLI entrypoint: preflight checks before SCP:SL capture."""

from __future__ import annotations

import argparse
from pathlib import Path

from scpsl_vision.devtools.readiness import CheckStatus, has_failures, run_capture_readiness


def main() -> None:
    parser = argparse.ArgumentParser(description="Check readiness for SCP:SL capture.")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--config", default=None)
    parser.add_argument("--plugins-dir", default=None)
    parser.add_argument("--require-log", action="store_true")
    parser.add_argument("--require-plugins", action="store_true")
    args = parser.parse_args()

    checks = run_capture_readiness(
        Path(args.repo_root),
        config_path=Path(args.config) if args.config else None,
        plugins_dir=Path(args.plugins_dir) if args.plugins_dir else None,
        require_log=args.require_log,
        require_plugins=args.require_plugins,
    )

    for check in checks:
        print(f"{check.status.value} {check.name}: {check.message}")

    if has_failures(checks):
        raise SystemExit(1)
    if any(check.status is CheckStatus.WARN for check in checks):
        raise SystemExit(2)


if __name__ == "__main__":
    main()
