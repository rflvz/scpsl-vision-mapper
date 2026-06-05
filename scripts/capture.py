"""CLI entrypoint: synchronized capture (DNT-480).

Thin layer — parses args, loads config, delegates to src/. No logic here.
"""

from __future__ import annotations

import argparse


def main() -> None:
    parser = argparse.ArgumentParser(description="Capture + label SCP:SL frames.")
    parser.add_argument("--config", default="configs/capture.yaml")
    args = parser.parse_args()

    # TODO(DNT-480): load config and run capture.synchronizer over the session.
    raise SystemExit(f"Not implemented yet (DNT-480). Config: {args.config}")


if __name__ == "__main__":
    main()
