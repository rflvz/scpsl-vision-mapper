# Architecture

This document explains *why* the system is shaped the way it is. For the directory map and
conventions, see [`../CLAUDE.md`](../CLAUDE.md). For the original vision, see
[`scpsl-vision-planning.md`](scpsl-vision-planning.md).

## 1. Topological, not metric

We build a graph of *which room connects to which, in what direction*. We do **not** estimate
distances or absolute coordinates. Pure visual odometry (Visual SLAM) fails in SCP:SL because the
corridors are geometrically repetitive and nearly identical: feature matching breaks and drift
accumulates fast. A topological graph solves the real problem — orientation — without that
fragility.

## 2. Screaming Architecture

Top-level Python packages name the **domain phases**, not technical layers:

```
capture/  dataset/  models/  pipeline/  visualization/  evaluation/
```

Opening `src/` tells you *what the system does*, and each package maps to a Linear milestone.

## 3. Pure domain core (hexagonal dependency rule)

`domain/` holds the stable truth — `RoomType`, `Direction`, `TopologicalGraph` — with **zero**
framework imports. The dependency arrows point inward:

```
domain  ◄── capture, dataset, models, pipeline, visualization, evaluation
```

This is what lets us swap the classifier (ResNet → siamese) or the renderer
(matplotlib → Pygame) without touching the graph that represents the route.

## 4. Polyglot monorepo with one contract

The C# plugin and the Python pipeline live together because they are coupled by exactly one
thing: the log line format (`docs/log-protocol.md`). Keeping them in one repo means that contract
cannot drift silently — a format change touches both sides in one commit.

## 5. Thin entrypoints

`scripts/` only parses args, loads config, and calls `src/`. No logic lives in entrypoints, so
the ML/CV logic stays unit-testable without launching the server or screen capture.

## 6. Config over hardcoding

Every threshold, path, and hyperparameter flows through `configs/*.yaml` → `config/settings.py`.
Nothing is hardcoded in modules.
