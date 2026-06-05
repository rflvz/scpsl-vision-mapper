# SCP:SL Vision Mapper

Computer-vision system that analyzes **SCP: Secret Laboratory** gameplay in real time and
builds a **topological map** (a graph) of the player's route: nodes are room types, edges are
transitions annotated with the direction taken.

The map is **topological, not metric** — no distances, no coordinates. This deliberately avoids
the drift problems of Visual SLAM in SCP:SL's repetitive corridors. See [`CLAUDE.md`](CLAUDE.md)
and [`docs/architecture.md`](docs/architecture.md) for the full rationale.

## Architecture at a glance

Polyglot monorepo:

- **`plugin/`** — C# EXILED plugin that logs ground-truth `RoomType` per tick (the labels).
- **`src/scpsl_vision/`** — Python pipeline (capture → dataset → classifier → graph), built on a
  pure, framework-free domain core (`domain/`).

The two halves share **one contract**: the log line format, documented in
[`docs/log-protocol.md`](docs/log-protocol.md).

## Getting started

```bash
# 1. Set up the Python environment (uv)
uv sync                       # core + dev deps (fast; no heavy ML deps)

# 2. Run the domain tests
uv run pytest

# 3. Lint / type-check
uv run ruff check .
uv run mypy src

# 4. Install ML/vision extras when you start each phase
uv sync --extra all           # torch, torchvision, opencv, mss, matplotlib, pygame
```

## Project phases (Linear: DNT-478 … DNT-489)

| Phase | What |
|---|---|
| 1 — Data infrastructure | Local server + EXILED, logging plugin, synchronized capture, dataset cleaning |
| 2 — Base classifier | Fine-tune ResNet18 / EfficientNet-B0, evaluate confusions |
| 3 — Graph pipeline | Transition detection, optical-flow direction, build + render graph |
| 4 — Real-match validation | Measure domain gap on real matches |
| 5 — Siamese (conditional) | Contingency net if the domain gap is too large |

## Repository layout

See [`CLAUDE.md`](CLAUDE.md) for the annotated directory tree and conventions.
