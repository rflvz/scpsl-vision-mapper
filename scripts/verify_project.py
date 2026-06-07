"""CLI entrypoint: run local Python + C# verification gates."""

from __future__ import annotations

import argparse
from pathlib import Path

from scpsl_vision.devtools.verification import run_verification


def main() -> None:
    parser = argparse.ArgumentParser(description="Run project verification gates.")
    parser.add_argument("--repo-root", default=".")
    parser.add_argument("--no-dotnet", action="store_true", help="skip C# plugin builds")
    args = parser.parse_args()

    results = run_verification(Path(args.repo_root), include_dotnet=not args.no_dotnet)
    for result in results:
        status = "PASS" if result.returncode == 0 else "FAIL"
        print(f"{status} {result.name}: {' '.join(result.command)}")

    if results and results[-1].returncode != 0:
        raise SystemExit(results[-1].returncode)


if __name__ == "__main__":
    main()
