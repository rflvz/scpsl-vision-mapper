"""Tests for the RoomType domain enum (contract with the EXILED plugin)."""

import pytest

from scpsl_vision.domain.room_type import RoomType


def test_maps_known_exiled_value():
    assert RoomType.from_exiled("LczStraight") is RoomType.LCZ_STRAIGHT
    assert RoomType.from_exiled("Lcz914") is RoomType.LCZ_914


def test_value_is_the_exiled_string():
    # The enum value must equal the raw string the plugin logs.
    assert RoomType.LCZ_T_CROSS.value == "LczTCross"


def test_unknown_value_fails_loudly():
    # Contract drift between plugin and enum must raise, not pass silently.
    with pytest.raises(ValueError):
        RoomType.from_exiled("HczArmory")
