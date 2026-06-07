"""Thin CLI tests for scripts/evaluate_real_matches.py."""

from __future__ import annotations

import subprocess
import sys


def test_evaluate_real_matches_help_exits_zero() -> None:
    result = subprocess.run(
        [sys.executable, "scripts/evaluate_real_matches.py", "--help"],
        capture_output=True,
        check=False,
        text=True,
    )

    assert result.returncode == 0
    assert "real-match" in result.stdout
