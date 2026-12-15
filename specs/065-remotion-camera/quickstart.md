# Quickstart: validating 065

Prerequisites: `sh bin/studio deps remotion`, GPU render (`sh bin/studio remotion status` → `gpu: yes`), and `tools/.venv`. Nothing here is paid.

## 1. Unit tests
```bash
sh tests/remotion/run.sh            # includes test_cam3d.py (esbuild + node) and test_camcheck.py
```
Expected, all pass:
- projection: twice as far gives half the size; behind or too near the camera gives null;
- the path hits its keys and never reverses;
- room camera at home is identical to the room;
- autoCam stays within its bounds;
- a 30° orbit gives a smooth turn with one front/back switch;
- kit hash of an old film unchanged;
- a template film opens with the camera on.

## 2. Old films unchanged (SC-003)
For `yawn-sleep`, `sneeze-jump` and `phone-battery`:
- the kit hash is the same before and after (`remotion status <film>` → "kit: same as the last build");
- 10 sampled stills match the frames of the existing raw video: mean difference ≤ 0.5.

## 3. Proof clip on the template (SC-001, SC-004, SC-009)
```bash
sh bin/studio remotion build bright-life-cam
sh bin/studio remotion camcheck bright-life-cam          # after US2; expect 0 problems
sh bin/studio qc motion films/bright-life-cam/out/bright-life-cam-depth.mp4 --shots films/bright-life-cam/episode/timeline.json
```
- Expected: the 3D version passes all four motion thresholds, and its mean is ≥ 30 % above the old version (3.14 measured).
- Make the old/new comparison video with the original sound and **watch it**: people stay on the floor, no empty edges, no flip.

## 4. Camera-first scene (SC-002, SC-008)
Rebuild `cam-test` on `kit/cam` (world set, scene path, cards):
```bash
sh bin/studio remotion camcheck cam-test
sh bin/studio qc motion films/cam-test/out/cam-test-raw.mp4 --shots films/cam-test/episode/timeline.json
```
Expected: mean motion ≥ 6, no weak shot, 0 `cam_reverse`.

## 5. Review board (SC-006)
```bash
time sh bin/studio remotion camboard bright-life-cam
```
Expected:
- ≤ 3 min for 20 s;
- four panels; the map shows the current shot's path solid;
- the film panel equals the film frame.

## 6. People turn and volume (SC-005, SC-009)
- A test shot in `cam-test` orbits 30° round a standing card. The turn changes by ≤ 0.1 of a quarter turn per frame, with at most one front/back switch.
- With the light from the left, the lit half of the head and torso is ≥ 12 % brighter than the shaded half.

## 7. New film from the template (SC-010)
```bash
sh bin/studio remotion new rmtest-cam --template bright-life && sh bin/studio remotion build rmtest-cam
```
Expected: it builds with the 3D camera on (`index.tsx` has `withCam`), with no extra setting. Then delete the test film.
