"""Tests for the RoomType domain enum (contract with the EXILED plugin).

The plugin logs the raw EXILED RoomType for every room. ``from_exiled`` is the
gatekeeper: modeled LCZ rooms map to an enum value, known-but-out-of-scope EXILED
rooms return ``None`` (skip), and strings EXILED would never emit raise (drift).
"""

import pytest

from scpsl_vision.domain.room_type import RoomType


def test_maps_known_exiled_value():
    assert RoomType.from_exiled("LczStraight") is RoomType.LCZ_STRAIGHT
    assert RoomType.from_exiled("Lcz914") is RoomType.LCZ_914


def test_maps_extended_lcz_rooms():
    # Second batch of modeled LCZ rooms (community codes VT/AL/GR/PT/PC/WC).
    assert RoomType.from_exiled("LczPlants") is RoomType.LCZ_PLANTS        # VT
    assert RoomType.from_exiled("LczAirlock") is RoomType.LCZ_AIRLOCK      # AL
    assert RoomType.from_exiled("LczGlassBox") is RoomType.LCZ_GLASS_BOX   # GR (GR-18)
    assert RoomType.from_exiled("Lcz173") is RoomType.LCZ_173              # PT (SCP-173)
    assert RoomType.from_exiled("LczCafe") is RoomType.LCZ_CAFE            # PC
    assert RoomType.from_exiled("LczToilets") is RoomType.LCZ_TOILETS      # WC


def test_maps_remaining_lcz_classification_rooms():
    # Final LCZ classification additions: TC-00/SCP-330 candy room and armory.
    assert RoomType.from_exiled("Lcz330") is RoomType.LCZ_330
    assert RoomType.from_exiled("LczArmory") is RoomType.LCZ_ARMORY
    assert RoomType.from_exiled("LczClassDSpawn") is RoomType.LCZ_CLASS_D_SPAWN


def test_maps_checkpoint_values_using_real_exiled_names():
    # EXILED emits LczCheckpointA/B — NOT LczChkpA/B. The enum must mirror EXILED.
    assert RoomType.from_exiled("LczCheckpointA") is RoomType.LCZ_CHECKPOINT_A
    assert RoomType.from_exiled("LczCheckpointB") is RoomType.LCZ_CHECKPOINT_B


def test_value_is_the_exiled_string():
    # The enum value must equal the raw string the plugin logs.
    assert RoomType.LCZ_T_CROSS.value == "LczTCross"
    assert RoomType.LCZ_CHECKPOINT_A.value == "LczCheckpointA"
    assert RoomType.LCZ_CHECKPOINT_B.value == "LczCheckpointB"


@pytest.mark.parametrize(
    "raw",
    [
        "HczArmory",      # a different zone — still a real EXILED room
        "EzCafeteria",
        "Pocket",
        "Surface",
        "Unknown",
    ],
)
def test_known_out_of_scope_room_returns_none(raw):
    # A real EXILED room outside LCZ scope is skipped (None), not an error.
    assert RoomType.from_exiled(raw) is None


@pytest.mark.parametrize("raw", ["LczChkpA", "NotARoom", "lczstraight", ""])
def test_unknown_string_fails_loudly(raw):
    # A string EXILED would never emit (incl. the OLD wrong checkpoint name)
    # means the plugin/enum contract drifted: raise, do not pass silently.
    with pytest.raises(ValueError):
        RoomType.from_exiled(raw)
