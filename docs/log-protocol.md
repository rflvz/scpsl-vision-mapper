# Log protocol — the C# ↔ Python contract

This is the **single source of truth** for the data the EXILED plugin (`plugin/`) writes and the
Python capture side (`src/scpsl_vision/capture/log_reader.py`) reads. If you change the format,
change it **here first**, then both sides in the same commit.

## Per-tick line

One line every `TickIntervalMs` (default 100ms), pipe-separated:

```
timestamp | RoomType | pos_x | pos_y | pos_z | rotation_y
```

| Field | Type | Notes |
|---|---|---|
| `timestamp` | int (ms) | Server wall-clock at the tick. Used to sync with captured frames (±100ms). |
| `RoomType` | string | Raw EXILED `RoomType` value (e.g. `LczStraight`). Mirrored by `domain/room_type.py`. |
| `pos_x/y/z` | float | Player position. Reserved for future use / debugging (the map is topological). |
| `rotation_y` | float | Player yaw. Useful cross-check for the optical-flow direction estimate. |

## Room-change event

When the player's room changes, an explicit marker line is emitted so the Python side detects
transitions precisely instead of inferring them from sampling alone. The `ROOM_CHANGE` sentinel
in field 2 distinguishes it from a tick line (which has a `RoomType` there):

```
timestamp | ROOM_CHANGE | old_room | new_room | pos_x | pos_y | pos_z | rotation_y
```

| Field | Type | Notes |
|---|---|---|
| `timestamp` | int (ms) | Server wall-clock at the crossing. Must be ≤ the next tick line's timestamp. |
| `ROOM_CHANGE` | literal | Fixed sentinel string. |
| `old_room` | string | Raw EXILED `RoomType` the player left. |
| `new_room` | string | Raw EXILED `RoomType` the player entered. Stored as the `LogTick.room_type`. |
| `pos_x/y/z` | float | Player position at the crossing (4 decimals, dot, invariant culture). |
| `rotation_y` | float | Player yaw at the crossing (4 decimals, dot, invariant culture). |

The plugin (`PlayerTracker`) detects the crossing by **polling** `Player.CurrentRoom` each tick —
EXILED has no per-player room-change event. One marker per crossing, emitted **before** the
same-tick tick line.

## Scope

Current scope is **LCZ only**. The plugin logs the **raw** EXILED `RoomType` for *every* room,
so `RoomType.from_exiled` (in `domain/room_type.py`) is the gatekeeper:

- **Modeled** LCZ room (the 15 classes) → mapped to a `RoomType`.
- **Known but out-of-scope** EXILED room (e.g. `LczClassDSpawn`, `HczArmory`, `Surface`) → returns
  `None`; the reader **skips** that line. This is not an error — it is just not in scope yet.
- **Not a known EXILED `RoomType`** at all → **raises** `ValueError`. Genuine drift between the
  plugin and EXILED fails loudly.

The set of known EXILED rooms is mirrored from EXILED's `RoomType.cs` (currently v9.13.2). When
the plugin bumps its EXILED version, re-sync that set and this doc in the same change.
