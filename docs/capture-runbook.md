# SCP:SL Capture Runbook

This is the shortest path to continue from the current state. Infrastructure is
ready; the remaining useful work is collecting enough clean frames for the 16
modeled LCZ classes.

## Quick path

1. Verify the repo and plugins:

   ```bash
   uv run python scripts/verify_project.py --repo-root .
   ```

2. Check capture readiness:

   ```bash
   uv run python scripts/preflight_capture.py --repo-root .
   ```

   Expected current result: config, server log, and both deployed EXILED plugins
   pass; dataset balance warns because classes are still below target.

3. Start/enter the local SCP:SL server, then enable capture mode from a console:

   ```text
   capturemode
   ```

4. Validate sync before collecting:

   ```bash
   uv run python scripts/capture.py --spike --duration 120 --fps 20
   ```

   Do not collect the dataset until this gate passes.

5. Collect frames:

   ```bash
   uv run python scripts/capture.py --duration 600 --fps 20 --batch-seconds 10
   ```

   Or collect until every clean class reaches `dataset.min_frames_per_class`:

   ```bash
   uv run python scripts/capture.py --until-complete --fps 20 --batch-seconds 10
   ```

   For OBS-like window capture via Windows Graphics Capture, use:

   ```bash
   uv run python scripts/capture.py --until-complete --fps 20 --batch-seconds 10 --capture-backend wgc
   ```

6. Re-check what is still missing:

   ```bash
   uv run python scripts/plan_collection.py --usable-fps 4
   uv run python scripts/clean_dataset.py --fail-under-min
   ```

## Current target

| Item | Value |
|------|-------|
| Modeled classes | 16 LCZ classes |
| Target per class | 200 clean frames |
| Current deficit | 3200 usable frames |
| Estimated capture time | ~12.5 min at 4 usable fps |

## Capture priorities

Use `scripts/plan_collection.py` as the source of truth. It prints the classes
with the largest missing count first and includes a route hint per room.

Current route hints:

- `Lcz173` — capture SCP-173 chamber from spawn-side and exit-side angles.
- `Lcz330` — capture TC-00/SCP-330 candy room from doorway and candy-facing angles.
- `Lcz914` — route around SCP-914 room interior and doorway.
- `LczAirlock` — walk airlock connector both directions.
- `LczArmory` — capture LCZ armory doorway, interior, and shelf-facing angles.
- `LczCafe` — walk cafeteria room edges and center aisle.
- `LczCheckpointA` / `LczCheckpointB` — walk both sides of each checkpoint gate.
- `LczCrossing` — circle 4-way crossings; include each approach angle.
- `LczCurve` — walk LCZ corner corridors from both directions.
- `LczGlassBox` — circle GR-18 glass box room; include box-facing angles.
- `LczPlants` — capture greenhouse/plants room from entrance and interior.
- `LczStraight` — walk generic LCZ corridor loops; avoid sprint blur.
- `LczTCross` — pause and approach T-junctions from all three branches.
- `LczToilets` — walk toilets room entrance, sinks, stalls, and exit angle.

## After dataset target is reached

1. Train the base classifier:

   ```bash
   uv sync --extra ml
   uv run python scripts/train_classifier.py --config configs/classifier.yaml
   ```

2. Evaluate it:

   ```bash
   uv run python scripts/evaluate.py --config configs/classifier.yaml
   ```

3. Run the live pipeline:

   ```bash
   uv run python scripts/run_pipeline.py --config configs/pipeline.yaml
   ```

4. Only consider the siamese fallback if real-match validation explicitly writes
   `siamese_recommended=true`.

## Troubleshooting

| Symptom | Check |
|---------|-------|
| `server-log` fails | Start the server and confirm `ScpslVisionLogger` is loaded. |
| plugin DLL missing | Run `uv run python scripts/deploy_plugins.py --repo-root .`. |
| sync spike p99 fails | Re-run inside one continuous round; avoid restart gaps. |
| dataset stays at 0 | Confirm SCP:SL window is visible and `--window-process SCPSL` can find it. |
| many noisy frames | Expected during realistic gameplay; train clean-only first, then opt into noisy frames for fine-tuning. |
| many unusable low-detail drops | Check `noisy_laplacian_min_threshold`; this is the hard floor, not the clean/noisy boundary. |
