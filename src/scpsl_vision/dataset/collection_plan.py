"""Plan targeted data-collection routes from dataset deficits."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from scpsl_vision.dataset.stats import class_counts
from scpsl_vision.domain.room_type import RoomType

_CAPTURE_HINTS: dict[RoomType, str] = {
    RoomType.LCZ_STRAIGHT: "walk generic LCZ corridor loops; avoid sprint blur",
    RoomType.LCZ_CURVE: "walk LCZ corner corridors from both directions",
    RoomType.LCZ_T_CROSS: "pause and approach T-junctions from all three branches",
    RoomType.LCZ_CROSSING: "circle 4-way crossings; include each approach angle",
    RoomType.LCZ_914: "route around SCP-914 room interior and doorway",
    RoomType.LCZ_CHECKPOINT_A: "walk both sides of Checkpoint A gate",
    RoomType.LCZ_CHECKPOINT_B: "walk both sides of Checkpoint B gate",
    RoomType.LCZ_PLANTS: "capture greenhouse/plants room from entrance and interior",
    RoomType.LCZ_AIRLOCK: "walk airlock connector both directions",
    RoomType.LCZ_GLASS_BOX: "circle GR-18 glass box room; include box-facing angles",
    RoomType.LCZ_173: "capture SCP-173 chamber from spawn-side and exit-side angles",
    RoomType.LCZ_CAFE: "walk cafeteria room edges and center aisle",
    RoomType.LCZ_TOILETS: "walk toilets room entrance, sinks, stalls, and exit angle",
    RoomType.LCZ_330: "capture TC-00/SCP-330 candy room from doorway and candy-facing angles",
    RoomType.LCZ_ARMORY: "capture LCZ armory doorway, interior, and shelf-facing angles",
    RoomType.LCZ_CLASS_D_SPAWN: "capture Class-D spawn cells, corridor, and exit angles",
}


@dataclass(frozen=True)
class ClassCollectionNeed:
    """How many frames a class still needs and how to collect them."""

    room_type: RoomType
    current: int
    target: int
    missing: int
    priority: int
    hint: str


def plan_collection(
    dataset_dir: Path,
    *,
    target_per_class: int,
) -> list[ClassCollectionNeed]:
    """Return classes below target, sorted by most missing frames first."""
    counts = class_counts(dataset_dir)
    needs: list[ClassCollectionNeed] = []
    for room_type, current in counts.items():
        missing = max(target_per_class - current, 0)
        if missing == 0:
            continue
        needs.append(
            ClassCollectionNeed(
                room_type=room_type,
                current=current,
                target=target_per_class,
                missing=missing,
                priority=missing,
                hint=_CAPTURE_HINTS[room_type],
            )
        )
    return sorted(needs, key=lambda need: (-need.priority, need.room_type.value))


def estimate_capture_minutes(
    needs: list[ClassCollectionNeed],
    *,
    usable_fps: float,
) -> float:
    """Estimate collection time from required usable frames and effective FPS."""
    if usable_fps <= 0:
        raise ValueError("usable_fps must be positive")
    total_frames = sum(need.missing for need in needs)
    return total_frames / usable_fps / 60.0
