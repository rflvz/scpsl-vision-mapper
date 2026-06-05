"""Orchestrate the live inference pipeline.

DNT-487. Wires capture -> classifier -> transition detection -> direction
estimation -> graph builder -> live renderer, per the inference diagram in
CLAUDE.md. This is orchestration only; all logic lives in the modules it calls.
"""

from __future__ import annotations

from scpsl_vision.config.settings import PipelineSettings


def run(settings: PipelineSettings) -> None:
    """Run the real-time pipeline until stopped.

    TODO(DNT-487): wire the full inference loop.
    """
    raise NotImplementedError("DNT-487: implement pipeline orchestration")
