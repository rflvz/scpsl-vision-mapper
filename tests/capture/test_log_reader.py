"""Tests for capture/log_reader.read_log — DNT-480.

Fixture log lines match the exact wire format in docs/log-protocol.md:
  Tick line:        timestamp|RoomType|pos_x|pos_y|pos_z|rotation_y
  Marker line:      timestamp|ROOM_CHANGE|old_room|new_room|pos_x|pos_y|pos_z|rotation_y
"""

from __future__ import annotations

import textwrap
from pathlib import Path

import pytest

from scpsl_vision.capture.log_reader import LogTick, read_log
from scpsl_vision.domain.room_type import RoomType

# ---------------------------------------------------------------------------
# Fixture log-line constants (match docs/log-protocol.md exactly)
# ---------------------------------------------------------------------------

TICK_LINE = "1748123456789|LczStraight|12.3456|0.0000|34.5678|180.0000\n"
MARKER_LINE = "1748123456901|ROOM_CHANGE|LczStraight|LczCurve|12.3456|0.0000|34.5678|175.0000\n"


def write_log(tmp_path: Path, content: str) -> Path:
    """Write content to a temp log file and return its path as str."""
    log_file = tmp_path / "server.log"
    log_file.write_text(content, encoding="utf-8")
    return log_file


# ---------------------------------------------------------------------------
# T-002 tests (RED phase — these must FAIL before implementation)
# ---------------------------------------------------------------------------


def test_valid_tick_line_parses_all_fields(tmp_path: Path) -> None:
    """A standard tick line produces a correctly-typed LogTick."""
    log = write_log(tmp_path, TICK_LINE)
    ticks = list(read_log(str(log)))
    assert len(ticks) == 1
    tick = ticks[0]
    assert isinstance(tick, LogTick)
    assert tick.timestamp_ms == 1748123456789
    assert tick.room_type is RoomType.LCZ_STRAIGHT
    assert tick.pos_x == pytest.approx(12.3456)
    assert tick.pos_y == pytest.approx(0.0)
    assert tick.pos_z == pytest.approx(34.5678)
    assert tick.rotation_y == pytest.approx(180.0)
    assert tick.is_room_change is False


def test_room_change_marker_parsed_correctly(tmp_path: Path) -> None:
    """A ROOM_CHANGE marker line sets is_room_change=True and room_type=new_room."""
    log = write_log(tmp_path, MARKER_LINE)
    ticks = list(read_log(str(log)))
    assert len(ticks) == 1
    tick = ticks[0]
    assert tick.is_room_change is True
    assert tick.room_type is RoomType.LCZ_CURVE  # new_room is field[3]
    assert tick.timestamp_ms == 1748123456901


def test_mixed_lines_yield_in_order(tmp_path: Path) -> None:
    """Log with a tick then a marker yields both in file order."""
    content = TICK_LINE + MARKER_LINE
    log = write_log(tmp_path, content)
    ticks = list(read_log(str(log)))
    assert len(ticks) == 2
    assert ticks[0].is_room_change is False
    assert ticks[1].is_room_change is True


def test_unknown_room_type_raises_value_error(tmp_path: Path) -> None:
    """An unknown RoomType string causes a ValueError (fail-loud contract)."""
    bad_line = "1748123456789|HczArmory|0.0000|0.0000|0.0000|0.0000\n"
    log = write_log(tmp_path, bad_line)
    with pytest.raises(ValueError):
        list(read_log(str(log)))


def test_malformed_line_wrong_field_count_raises_with_line_number(tmp_path: Path) -> None:
    """A line with the wrong number of fields raises ValueError mentioning the line number."""
    bad_line = "1748123456789|LczStraight|12.3456\n"  # only 3 fields
    log = write_log(tmp_path, bad_line)
    with pytest.raises(ValueError, match="line 1"):
        list(read_log(str(log)))


def test_empty_file_yields_nothing(tmp_path: Path) -> None:
    """An empty log file produces zero ticks with no exception."""
    log = write_log(tmp_path, "")
    ticks = list(read_log(str(log)))
    assert ticks == []


def test_trailing_newline_does_not_produce_empty_tick(tmp_path: Path) -> None:
    """A log that ends with a newline after the last tick emits only one tick."""
    content = TICK_LINE  # already ends with \n
    log = write_log(tmp_path, content)
    ticks = list(read_log(str(log)))
    assert len(ticks) == 1


def test_multiple_trailing_newlines_yield_no_empty_ticks(tmp_path: Path) -> None:
    """Multiple trailing newlines do not produce spurious empty ticks."""
    content = TICK_LINE + "\n\n"
    log = write_log(tmp_path, content)
    ticks = list(read_log(str(log)))
    assert len(ticks) == 1


def test_malformed_marker_line_wrong_field_count_raises(tmp_path: Path) -> None:
    """A ROOM_CHANGE marker with the wrong field count raises ValueError with line number."""
    bad = "1748123456901|ROOM_CHANGE|LczStraight\n"  # missing new_room + coords
    log = write_log(tmp_path, bad)
    with pytest.raises(ValueError, match="line 1"):
        list(read_log(str(log)))


def test_line_number_in_error_reflects_actual_position(tmp_path: Path) -> None:
    """ValueError reports the correct 1-based line number of the bad line."""
    content = textwrap.dedent("""\
        1748123456789|LczStraight|12.3456|0.0000|34.5678|180.0000
        1748123456800|LczCurve|1.0000|0.0000|2.0000|90.0000
        BAD_LINE
    """)
    log = write_log(tmp_path, content)
    with pytest.raises(ValueError, match="line 3"):
        list(read_log(str(log)))
