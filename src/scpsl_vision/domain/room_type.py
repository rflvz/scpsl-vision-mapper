"""Room types the system can recognize.

This enum is one end of the contract with the C# EXILED plugin: it MUST mirror
the subset of EXILED's ``RoomType`` that the plugin emits in its log lines.
See ``docs/log-protocol.md``.

Scope note: the initial phase covers Light Containment Zone (LCZ) only. HCZ and
EZ classes are added in later phases. The plugin logs the *raw* EXILED RoomType
for every room, so this module is the gatekeeper that decides, per raw value:

* a **modeled** room (one of the LCZ classes below)  → return the enum value;
* a **known but out-of-scope** EXILED room           → return ``None`` (skip it);
* a value that is **not a known EXILED RoomType**     → raise (real contract drift).

This module is part of the pure domain core: no PyTorch, OpenCV, or mss imports.
"""

from __future__ import annotations

from enum import StrEnum

# Full mirror of EXILED's RoomType enum (ExMod-Team fork, verified against
# v9.13.2: EXILED/Exiled.API/Enums/RoomType.cs). This set lets us distinguish a
# real EXILED room that we simply don't model yet (skip it) from a string EXILED
# would never emit (fail loud — the plugin/enum contract drifted).
#
# CONTRACT: when bumping the EXILED version the plugin targets, re-sync this set
# with that version's RoomType.cs (and docs/log-protocol.md).
_KNOWN_EXILED_ROOMS: frozenset[str] = frozenset(
    {
        "Unknown",
        # --- Light Containment Zone ---
        "LczArmory",
        "LczCurve",
        "LczStraight",
        "Lcz914",
        "LczCrossing",
        "LczTCross",
        "LczCafe",
        "LczPlants",
        "LczToilets",
        "LczAirlock",
        "Lcz173",
        "LczClassDSpawn",
        "LczCheckpointB",
        "LczGlassBox",
        "LczCheckpointA",
        "Lcz330",
        # --- Heavy Containment Zone ---
        "Hcz079",
        "HczEzCheckpointA",
        "HczEzCheckpointB",
        "HczArmory",
        "Hcz939",
        "HczHid",
        "Hcz049",
        "HczCrossing",
        "Hcz106",
        "HczNuke",
        "HczTesla",
        "HczCurve",
        "Hcz096",
        "HczStraight",
        "HczTestRoom",
        "HczElevatorA",
        "HczElevatorB",
        "HczDss08",
        "HczCrossRoomWater",
        "HczCornerDeep",
        "HczIntersectionJunk",
        "HczIntersection",
        "HczStraightC",
        "HczStraightPipeRoom",
        "HczStraightVariant",
        "Hcz127",
        "HczServerRoom",
        "HczIncineratorWayside",
        "HczDss12",
        "HczLoadingBay",
        # --- Entrance Zone ---
        "EzVent",
        "EzIntercom",
        "EzGateA",
        "EzDownstairsPcs",
        "EzCurve",
        "EzPcs",
        "EzCrossing",
        "EzCollapsedTunnel",
        "EzConference",
        "EzChef",
        "EzStraight",
        "EzStraightColumn",
        "EzCafeteria",
        "EzUpstairsPcs",
        "EzGateB",
        "EzShelter",
        "EzTCross",
        "EzCheckpointHallwayA",
        "EzCheckpointHallwayB",
        "EzSmallrooms",
        # --- Special ---
        "Pocket",
        "Surface",
    }
)


class RoomType(StrEnum):
    """A topological room class. The graph's nodes are values of this enum.

    Values are the exact raw EXILED ``RoomType`` strings the plugin logs.
    """

    LCZ_STRAIGHT = "LczStraight"
    LCZ_CURVE = "LczCurve"
    LCZ_T_CROSS = "LczTCross"
    LCZ_CROSSING = "LczCrossing"
    LCZ_914 = "Lcz914"
    LCZ_CHECKPOINT_A = "LczCheckpointA"
    LCZ_CHECKPOINT_B = "LczCheckpointB"
    # Extended LCZ rooms (community codes): VT/AL/GR/PT/PC/WC.
    LCZ_PLANTS = "LczPlants"  # VT — greenhouse
    LCZ_AIRLOCK = "LczAirlock"  # AL
    LCZ_GLASS_BOX = "LczGlassBox"  # GR — GR-18 glass box
    LCZ_173 = "Lcz173"  # PT — SCP-173 chamber ("peanut")
    LCZ_CAFE = "LczCafe"  # PC
    LCZ_TOILETS = "LczToilets"  # WC
    LCZ_330 = "Lcz330"  # TC-00 — SCP-330 candy room
    LCZ_ARMORY = "LczArmory"
    LCZ_CLASS_D_SPAWN = "LczClassDSpawn"

    @classmethod
    def from_exiled(cls, raw: str) -> RoomType | None:
        """Map a raw EXILED ``RoomType`` string (as logged) to this enum.

        Returns:
            The matching ``RoomType`` if ``raw`` is a modeled LCZ class;
            ``None`` if ``raw`` is a valid EXILED room outside the current scope
            (the caller skips it — it is not an error).

        Raises:
            ValueError: if ``raw`` is not a known EXILED ``RoomType`` at all, so
                genuine contract drift between the plugin and EXILED fails loudly
                instead of silently dropping data.
        """
        try:
            return cls(raw)
        except ValueError:
            pass
        if raw in _KNOWN_EXILED_ROOMS:
            return None
        raise ValueError(
            f"unknown EXILED RoomType {raw!r}: neither a modeled class nor a "
            f"known EXILED room — plugin/enum contract drift?"
        )
