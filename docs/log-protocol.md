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

When the player's room changes, an explicit marker is emitted so the Python side can detect
transitions precisely instead of inferring them from sampling alone. Format TBD during DNT-479
(e.g. a flagged line or a separate event line); document the exact shape here when implemented.

## Scope

Current scope is **LCZ only**. `RoomType` values outside the LCZ set defined in
`domain/room_type.py` must make `RoomType.from_exiled` raise — contract drift fails loudly.
