"""Room types the system can recognize.

This enum is one end of the contract with the C# EXILED plugin: it MUST mirror
the subset of EXILED's ``RoomType`` that the plugin emits in its log lines.
See ``docs/log-protocol.md``.

Scope note: the initial phase covers Light Containment Zone (LCZ) only. HCZ and
EZ classes are added in later phases.

This module is part of the pure domain core: no PyTorch, OpenCV, or mss imports.
"""

from __future__ import annotations

from enum import StrEnum


class RoomType(StrEnum):
    """A topological room class. The graph's nodes are values of this enum."""

    LCZ_STRAIGHT = "LczStraight"
    LCZ_CURVE = "LczCurve"
    LCZ_T_CROSS = "LczTCross"
    LCZ_CROSSING = "LczCrossing"
    LCZ_914 = "Lcz914"
    LCZ_CHKP_A = "LczChkpA"
    LCZ_CHKP_B = "LczChkpB"

    @classmethod
    def from_exiled(cls, raw: str) -> RoomType:
        """Map a raw EXILED ``RoomType`` string (as logged) to this enum.

        Raises ``ValueError`` if the value is outside the current LCZ scope, so
        contract drift between the plugin and this enum fails loudly.
        """
        return cls(raw)
