# SCP:SL Vision Mapper

Computer-vision system that analyzes **SCP: Secret Laboratory** gameplay in real time and
builds a **topological map** (a graph) of the player's route through the facility, identifying
room types and the connections between them.

- **Nodes** = room types (straight corridor, curve, T-junction, crossing, SCP-914, checkpoint)
- **Edges** = transitions between rooms, annotated with the direction taken (left / straight / right)

Linear project: `SCP:SL Vision Mapper` (team `DNT`). Tickets `DNT-478` … `DNT-489`.

---

## Core design decision (read this first)

The map is **topological, NOT metric**. We never estimate distances or absolute coordinates.
"After node A, turning right, there is a T-junction node B" — that is enough to orient yourself
in SCP:SL.

We deliberately reject **pure visual odometry / Visual SLAM**. SCP:SL corridors are
geometrically repetitive and nearly identical, which wrecks feature matching and causes
drift that accumulates fast. The topological graph solves the same practical problem without
that fragility. **Do not introduce metric pose estimation or SLAM** — it contradicts the
project's foundational decision.

---

## Architecture

This codebase follows **Screaming Architecture**: top-level packages name *what the system does*
(capture, dataset, pipeline, topology), not technical layers. It is reinforced with a
**pure domain core** (hexagonal-style dependency rule).

### Dependency rule

```
domain/  ←  capture/  dataset/  models/  pipeline/  visualization/  evaluation/
  ▲
  └── pure: no PyTorch, no OpenCV, no mss. Only stdlib + dataclasses/enums.
```

- `domain/` is the **stable truth** of the system (`RoomType`, `Direction`, `TopologicalGraph`).
  It depends on nothing external and must never import a framework.
- Everything else depends inward on `domain/`, never the other way around.
- This is what lets us swap ResNet → siamese, or matplotlib → Pygame, without touching the graph.

### Polyglot monorepo

| Component | Language / Runtime | Responsibility |
|---|---|---|
| `plugin/` | C# (.NET) + **EXILED** | Runs inside the dedicated SCP:SL server. Logs ground-truth `RoomType` per tick. |
| `src/scpsl_vision/` | Python 3.11+ | Capture, dataset, training, inference, graph, visualization. |

The two halves are coupled by **one contract**: the log line format. It is documented in
`docs/log-protocol.md` and is the single source of truth for both sides. **If you change the
log format on either side, update that doc and the other side in the same change.**

```
timestamp | RoomType | pos_x | pos_y | pos_z | rotation_y
```

Plus discrete **room-change events** so transitions are detected precisely.

---

## Directory layout

```
plugin/ScpslVisionLogger/   C# EXILED plugin (DNT-478, DNT-479)
src/scpsl_vision/
  domain/                   Pure core: RoomType, Direction, topology graph
  capture/                  Fase 1 — mss screen grab + log sync (DNT-480)
  dataset/                  Fase 1 — cleaning + ImageFolder builder (DNT-481, DNT-482)
  models/classifier/        Fase 2 — ResNet18 / EfficientNet-B0 (DNT-483, DNT-484)
  models/siamese/           Fase 5 — conditional contingency net (DNT-489)
  pipeline/                 Fase 3 — transition, optical flow, graph builder (DNT-485..487)
  visualization/            Fase 3 — live graph render (DNT-487)
  evaluation/               Fase 4 — real-match validation, domain-gap analysis (DNT-488)
  config/                   Centralized settings
scripts/                    Thin CLI entrypoints (no logic — they call src/)
configs/                    Declarative YAML config (no hardcoded params)
data/                       gitignored: raw/, dataset/ (ImageFolder), runs/
models/                     gitignored: trained checkpoints
notebooks/                  Exploration, confusion analysis
tests/                      Mirrors src/ structure
docs/                       architecture.md, log-protocol.md, planning
```

---

## Target node classes (LCZ first)

Initial phase is scoped to **Light Containment Zone**. HCZ and EZ come in later phases.

| Class | Description |
|---|---|
| `LczStraight` | Straight corridor |
| `LczCurve` | Corner / curve |
| `LczTCross` | T-junction |
| `LczCrossing` | 4-way crossing |
| `Lcz914` | Room with the SCP-914 machine |
| `LczCheckpointA` / `LczCheckpointB` | Checkpoints with metal gate |
| `LczPlants` | Greenhouse (community code `VT`) |
| `LczAirlock` | Airlock connector (`AL`) |
| `LczGlassBox` | GR-18 glass box (`GR`) |
| `Lcz173` | SCP-173 chamber (`PT`) |
| `LczCafe` | Cafeteria (`PC`) |
| `LczToilets` | Toilets (`WC`) |

`domain/room_type.py` **must mirror** the EXILED `RoomType` enum the plugin emits. They are two
ends of the same contract.

---

## Inference pipeline

```
Current frame
   ├─► CNN classifier ─────────► current RoomType
   └─► diff vs previous frame
          ├─ diff.mean() > threshold ─► TRANSITION
          │      ├─► optical flow ─► direction (left / straight / right)
          │      └─► add edge to graph
          └─ else ─► stay on current node
```

---

## Tech stack

| Concern | Technology |
|---|---|
| Server logging plugin | C# + EXILED |
| Screen capture | Python + `mss` |
| Sync | shared timestamps, ±100ms tolerance buffer |
| Base classifier | PyTorch — ResNet18 or EfficientNet-B0 (fine-tuned) |
| Transition detection | OpenCV — consecutive-frame difference |
| Turn-direction estimation | Optical flow at the transition moment |
| Graph | NetworkX |
| Live render | matplotlib or Pygame (decided at integration) |

---

## Dataset strategy — zero manual labeling

EXILED exposes the exact `RoomType` the player is in at every moment. The server *knows* the
class; the capture script reads it and saves the frame already labeled. **No human annotation.**

Frames are written directly into torchvision `ImageFolder` layouts (one folder per class).

**Automatic cleaning/routing** (DNT-481), integrated into capture flow:
- Discard **transition** frames between rooms; they are ambiguous.
- Discard dark frames below the configured visibility floor.
- Route low-detail-but-usable frames into `data/dataset_noisy/` with the same labels.
- Keep high-detail frames in `data/dataset/`.

The Laplacian score is a clean/noisy routing signal plus a hard unusable floor,
not a hard "LCZ is blurry" rejection rule. LCZ is gray and low-contrast by
design, so noisy frames remain available for realistic fine-tuning.

---

## Conventions

- **`scripts/` carries no logic.** Entrypoints only parse args, load config, and call `src/`.
  All testable logic lives in `src/scpsl_vision/`. This is non-negotiable — it is what keeps
  the ML logic unit-testable without launching the server or `mss`.
- **No hardcoded hyperparameters or paths.** Thresholds, model choice, capture interval → `configs/*.yaml`.
- **`domain/` stays framework-free.** A PyTorch import inside `domain/` is a bug.
- **`tests/` mirrors `src/`.** New module in `src/scpsl_vision/X/` → matching test in `tests/X/`.
- **Python**: 3.11+, type hints everywhere, `ruff` + `mypy`. Dependency management via `uv` (`pyproject.toml`).
- **Tests**: `pytest`. **Strict TDD mode is active** — write the failing test first.
- **Commits**: Conventional Commits. Branch names follow the Linear ticket
  (e.g. `rafaceitunoalvarez/dnt-480-...`).
- **Artifact language**: code, comments, and docs in **English**. Chat may be in Spanish.

---

## Phase / ticket map

| Phase | Tickets | Area |
|---|---|---|
| **1 — Data infrastructure** | DNT-478 (server+EXILED), DNT-479 (plugin), DNT-480 (capture), DNT-481 (cleaning), DNT-482 (LCZ dataset) | `plugin/`, `capture/`, `dataset/` |
| **2 — Base classifier** | DNT-483 (train), DNT-484 (evaluate + confusion) | `models/classifier/` |
| **3 — Graph pipeline** | DNT-485 (transitions), DNT-486 (optical flow), DNT-487 (build+render) | `pipeline/`, `visualization/` |
| **4 — Real-match validation** | DNT-488 (validate + measure domain gap) | `evaluation/` |
| **5 — Siamese (conditional)** | DNT-489 (auto-paired siamese net) | `models/siamese/` |

Phase 5 triggers **only** if Phase 4 concludes the domain gap is too large. The siamese net
learns visual *similarity* (positive pairs = same `RoomType`, negative = different) from the
existing server dataset — robust to lighting/occlusion **without any extra labeling**.

---

## Known risks

| Risk | Impact | Mitigation |
|---|---|---|
| SCP-079 blackouts | Classifier fails in total darkness | Detect dark frame, mark low-confidence |
| Visually similar generic corridors | Straight ↔ Curve confusion at some angles | More data for those classes, aggressive augmentation |
| Capture/logging latency | Timestamp desync | Sync buffer, ±100ms tolerance |
| Domain gap in real matches | Model doesn't generalize | Siamese net (Phase 5) |

---

## Common commands

> The repo is not scaffolded yet. These are the intended entrypoints once `src/` exists.

```bash
# Python env (uv)
uv sync                              # install deps from pyproject.toml
uv run pytest                        # run tests
uv run ruff check . && uv run mypy src

# Pipeline
uv run python scripts/capture.py --config configs/capture.yaml
uv run python scripts/clean_dataset.py
uv run python scripts/train_classifier.py --config configs/classifier.yaml
uv run python scripts/evaluate.py
uv run python scripts/run_pipeline.py --config configs/pipeline.yaml

# C# plugin
dotnet build plugin/ScpslVisionLogger    # output .dll → server EXILED/Plugins
```
