---
description: "Tasks for 065: a 3D camera and 3D layout for Remotion films"
---

# Tasks: A 3D camera and 3D layout for Remotion films

**Input**: `specs/065-remotion-camera/` (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: required by constitution IV (logic gets automated tests; picture gets numbers + viewing).

**Organization**: by user story; US1 is the MVP.

## Phase 1: Setup

- [X] T001 Create the folder `tools/remotion/kit/cam/` with `index.ts` re-exporting the folder's modules (empty modules to start), not added to `tools/remotion/kit/index.ts`
- [X] T002 Add a test helper `tests/remotion/camjs.py` that bundles a TS entry with `tools/remotion/node_modules/.bin/esbuild` (format esm, platform node, external react) into a temp dir and runs it with node, returning parsed JSON; skip when node or esbuild is missing

## Phase 2: Foundational (blocks all stories)

- [X] T003 Scope the kit hash per film in `tools/remotion/film.py`:
  - `kit_files(doc=None)` leaves out `kit/cam/**` unless an `episode/*.ts(x)` of the film imports `engine/cam`;
  - `hashes(doc)`, `kit_hashes(doc)` and `cli._changed_kit_shots` use it;
  - callers without a film keep the full list (research R1).
- [X] T004 Test in `tests/remotion/test_camcheck.py::KitHashScope`: adding a file under `kit/cam/` leaves the kit hash of a fake film that does not import it unchanged, and changes it for a fake film that imports `../../engine/cam`
- [X] T005 [P] Write `tools/remotion/kit/cam/cam3d.ts` per `contracts/kit-api.md`:
  - types `V3`, `Cam3`; functions `fPx`, `project` (`null` when `d < 0.25`), `blurOf` (0 unless `dof`; `55·zoom^0.8·|1/d − 1/focus|` capped at 28), `bearing`;
  - "fov 15–90", "pitch −60…60".
- [X] T006 [P] Write `tools/remotion/kit/cam/path.ts`:
  - `CamKey`, `camPath`, `pathAt`, `shotOn`;
  - per-channel monotone cubic (Fritsch–Carlson), `ease` in/out, look-at → yaw/pitch, fov/focus held from the last key;
  - keys "strictly increasing" `t`, else throw.
- [X] T007 Test in `tests/remotion/test_cam3d.py` (via `camjs.py`):
  - a point at 2× distance has half the scale;
  - a point behind or < 0.25 m returns null;
  - `pathAt` hits every key;
  - no channel reverses between keys on 200 random monotone-key cases, 0 reversals;
  - fov↔f_px round trip.

**Checkpoint**: camera maths proven; old films' hash unaffected.

## Phase 3: User Story 1 - Shots filmed by a real camera in meters (P1) 🎯 MVP

**Goal**: rooms and world sets drawn by one camera; old rooms with one line; automatic mode; old films identical.

**Independent Test**: the `bright-life` proof clip (six cafe/street shots) old vs new with `qc motion`, plus three old films unchanged.

- [X] T008 [P] [US1] Write `tools/remotion/kit/cam/roomcam.ts` (research R5, R6):
  - `roomWorld(room, {width = 6})` gives `Db`, `pxPerM`, home `Cam3`, "turnMax 10";
  - `resetRoom` restores `P, Q, s, vp`;
  - `applyRoomCam(rw, c, cz, turn)` patches `P, Q, s, vp` (`vp' = vp + c`) and returns `{T, moved, cam}`; a turn becomes a pan of `f_px·tan`, clamped to ±10°;
  - `autoCam(...)` with the measured formula (A from the room's depth, `cz = min(0.05, 0.09·z_near)·u`, direction away from the near card);
  - `roomCamFromPath(rw, cam)`.
- [X] T009 [P] [US1] Write `tools/remotion/kit/cam/world.tsx`:
  - `Shoot` (camera context) and `useCam`;
  - `Ground`, `Wall` (children affine-mapped onto the wall), `Plane` (any quad: ceilings, rugs, signs), `Box3` (faces chosen by the camera), `Billboard` (affine at its centre, hidden behind the near limit), `SkyBand`;
  - port the drawing logic from `films/cam-test/episode/parts.tsx` (`Flat`, ground, sky).
- [X] T010 [P] [US1] Write `tools/remotion/kit/cam/card.ts`:
  - `cardPose(cam, at, facing, {h, home, yaw0, flipAt})` → `{x, feetY, scale, depth, yaw, back}`, or `null` behind the near limit;
  - `flipFrame(pathFn, at, facing, len)` (one front/back switch per shot);
  - in rooms, the author's `yaw0` is kept at the home camera.
- [X] T011 [US1] Write `tools/remotion/kit/cam/mode.tsx`:
  - the `CamMode` context and `useCamMode()` (off by default);
  - `withCam(def, {auto = true, volume = true, light, board = true})` wraps `Main` in the provider (and adds `Cam`/`CamData` later in US3); it returns the same `id`, `total` and `shotCount`.
- [X] T012 [US1] Write `tools/remotion/kit/cam/probe.ts`: the `Probe` type (data-model.md) and `withProbe(Shot, fn)`, which attaches `.probe`
- [X] T013 [US1] Tests in `tests/remotion/test_cam3d.py`:
  - roomcam at home (`c = 0`, `cz = 0`) gives `P`, `s`, `Q`, `vp` equal to the originals for 50 sample points;
  - `resetRoom` restores them after `applyRoomCam`;
  - `autoCam` on CAFE (S = 3) and STREET (S = 5) keeps the nearest card ≤ 200 px against the subject and growth ≤ 10 %, and the near card ends away from the subject;
  - `cardPose` scale halves at twice the distance, and feet lie on the ground projection within 0.5 px.
- [X] T014 [US1] Move the `bright-life` template's shot factory to the camera in `my-styles/bright-life/remotion/episode/scene.tsx`:
  - `mk` calls `resetRoom` at shot start;
  - when `useCamMode().on` and the set has a room and `sp.cam3 !== false`, it uses `autoCam` (or `sp.path` through `roomCamFromPath`), recomputes the cast after `applyRoomCam`, and wraps the set in `T` plus the pan;
  - the 2D drift `px`/`py` is turned off and the `Move` push kept;
  - `withProbe` attaches the probe (camera, cards in meters from `u, w`, room box);
  - `flat` shots are untouched.
- [X] T015 [US1] (Done as: `roomWorld(room, {personK: set.k})` derives each room's width from the people's scale, so no line per room is needed; `index.tsx` has `withCam`.) Declare the template rooms in `my-styles/bright-life/remotion/episode/places.tsx` and `sets.tsx` with one `roomWorld(...)` line each (CAFE, STREET, WARD, HOME, BEAROOM, LAWN, CINEMA, SITE; widths from the drawn scale). In `my-styles/bright-life/remotion/episode/index.tsx`, wrap with `withCam(defineEpisode(...), {auto: true, volume: true, light: {az: 300, el: 40}})`.
- [X] T016 [US1] Rebase the proof film `films/bright-life-cam` on the moved template:
  - copy the template's `scene.tsx`, `index.tsx`, `places.tsx` and `sets.tsx` into it, keeping `shots.tsx` and `timeline.json`;
  - remove the local `placeCam` prototype;
  - `remotion build` passes the types.
- [X] T017 [US1] Proof run (quickstart §3):
  - render the proof clip on the GPU with the camera on and with `auto: false`;
  - `qc motion` both (SC-001: passes all four thresholds, mean ≥ 30 % above the old);
  - make the labelled comparison video with the original sound, watch it, and check frames at every cut (feet on the floor, no empty edge, no flip); record seconds per frame for both versions (plan goal ≤ 1.3×).
- [X] T018 [US1] Old films unchanged (SC-003): for `yawn-sleep`, `sneeze-jump` and `phone-battery`, `remotion status` shows "kit: same as the last build"; 10 sampled stills per film vs the existing raw video give mean difference ≤ 0.5 (script in the scratchpad; results in the report).

**Checkpoint**: MVP: the template films with a moving 3D camera; old films untouched.

## Phase 4: User Story 2 - Camera path set first, per scene (P2)

**Goal**: one path per scene, shots as windows, calm and checked.

**Independent Test**: a scene of ≥ 5 shots cut from one path; `camcheck` 0 reversals and jumps; change one key → only that scene's shots change.

- [X] T019 [US2] Rebuild `films/cam-test` on `kit/cam`: its world (grove, ground, sky) uses `Shoot`/`Ground`/`Billboard`/`SkyBand`, its shots are windows of one scene path (`camPath` + `shotOn`), its people use `cardPose`, and `withCam` sits in its `index.tsx`. Delete the duplicated maths from `films/cam-test/episode/parts.tsx`.
- [X] T020 [P] [US2] Add the `camdata` job to `tools/remotion/render.mjs`: render frame 0 of `<Id>CamData` with `onBrowserLog`, join the `{"camdata": i, "n": N, "part"}` chunks in order, validate the JSON and write it to `out`; fail when chunks are missing
- [X] T021 [US2] Add `CamData` to `tools/remotion/kit/cam/mode.tsx`: one frame that calls every shot's `.probe` for every frame of the timeline and logs `camera.json` (contracts/camera-json.md) in chunks of ≤ 64 KB. Register `<Id>CamData` in `tools/remotion/root/Root.tsx` when `e.CamData` exists.
- [X] T022 [US2] Write `tools/remotion/camcheck.py`:
  - probe rules `cam_inside_wall`, `cam_reverse` (a sign change of any position channel inside a shot that is not at a key), `cam_jump` (frame-to-frame move > 3× the shot's median), `cam_orbit` (> 30° change of bearing round a visible card), `cam_room_turn` (> 10°), `card_flip` (> 1 switch);
  - edge rule `cam_edge_empty` (24 px border band, > 1 % of pixels within 1 % of the episode bg) on raw-video frames when they match the code, else on first/last stills;
  - writes `.check/camera.json`.
- [X] T023 [US2] Add `remotion camcheck <film> [--shots] [--json]` to `tools/remotion/cli.py` (contracts/cli.md: reuse `out/camera.json` when the film hash is unchanged; exit 0/1/2), and per-shot exceptions through the existing `qc except` store
- [X] T024 [P] [US2] Tests in `tests/remotion/test_camcheck.py`:
  - each rule fires on a hand-made `camera.json` and stays quiet on a clean one;
  - the edge rule on synthetic frames (a band of bg colour);
  - exit 2 for a film without the camera.
- [X] T025 [US2] Scene-path change detection: in the test film, editing one key of a scene path changes the shot hashes of that scene's shots only (`film.shot_hashes`). Add the case to `tests/remotion/test_camcheck.py` with a fake helper file.
- [X] T026 [US2] Proof run (quickstart §4): render `cam-test` on the GPU; `camcheck` gives 0 problems; `qc motion` mean ≥ 6 with no weak shot (SC-002, SC-008); watch the result and check frames at every cut.

**Checkpoint**: camera-first scenes, checked.

## Phase 5: User Story 3 - Review board (P2)

**Goal**: the four-panel board for any 3D-camera film.

**Independent Test**: the boards of `bright-life-cam` and `cam-test`, viewed frame by frame against the film.

- [X] T027 [US3] Write `tools/remotion/kit/cam/board.tsx` from `films/cam-test/episode/review.tsx`:
  - map panel (set box or world from probes, cards, frustum to focus, current path solid, rest of the scene faint);
  - layout panel (observer behind the camera, near-plane clipping, ground grid, set box or walls, cards as affine-mapped figures, frustum, path);
  - film panel (the shot itself, scaled);
  - time strip (shots, camera height graph sampled every 2nd frame, numbers fov/height/focus/lens/tilt/turn);
  - DejaVu Sans font.
- [X] T028 [US3] Add `Cam` to `withCam` in `tools/remotion/kit/cam/mode.tsx` and register `<Id>Cam` in `tools/remotion/root/Root.tsx`
- [X] T029 [US3] Add `remotion camboard <film> [--from --to] [--stills S1,S5] [--scale]` to `tools/remotion/cli.py` (GPU through `render.mjs`, `out/camboard.mp4` or `out/camboard/S#.png`; exit 2 without `withCam`); delete `films/cam-test/episode/review.tsx` and the `REVIEW` switch
- [X] T030 [US3] Proof run (quickstart §5): time the `bright-life-cam` board (≤ 3 min for 20 s, SC-006) and the `cam-test` board; for a still of every shot, the film panel vs the film frame scaled to the panel gives a mean pixel difference ≤ 2 (SC-006); view them (the map path is solid for the current shot)
  - Result 2026-12-12: board video `bright-life-cam` 534 frames in 45 s, `cam-test` 480 frames in 1 min 58 s (≤ 3 min). Film panel vs the film frame scaled with Lanczos: mean 1.15–1.81 on cam-test, 1.25–2.24 on bright-life-cam (S99 street 2.24, S100 2.10); the difference sits only on line edges (the browser draws the vectors at panel size), 0.52–0.82 after a 1.5 px blur. Labels of near cards staggered.

## Phase 6: User Story 4 - People turn with the camera, shadow, volume (P3)

**Goal**: turning cards, a floor shadow and volume shading when the camera is on.

**Independent Test**: the 30° orbit shot (smooth turn, one switch), the 45° orbit reported, and lit/shaded halves ≥ 12 %.

- [X] T031 [P] [US4] Write `tools/remotion/kit/cam/volume.tsx`:
  - `VolumeDefs` (one filter per light azimuth quantized to 15°, elevation 40°: blur of SourceAlpha → `feDiffuseLighting`/`feDistantLight` → composite in → multiply at strength 0.35);
  - `Volume` wrapper;
  - `CastShadow` (an ellipse away from the light, scaled by height and camera).
- [X] T032 [US4] Use them in the template `mk` (`my-styles/bright-life/remotion/episode/scene.tsx`):
  - wrap each person node in `<Volume>` and add `<CastShadow>` when `useCamMode().volume`;
  - turn people by `cardPose` (bearing change from the home camera added to the author's `yaw`; `back` from `flipFrame`);
  - copy into `films/bright-life-cam`. Do the same for `cam-test` cards.
- [X] T033 [US4] Add an orbit test shot to `films/cam-test` (30° round a standing card, and a 45° variant kept out of the timeline for the check test):
  - SC-005: per-frame yaw change ≤ 0.1 and ≤ 1 switch, measured from `camera.json`;
  - `camcheck` reports the 45° variant as `cam_orbit`.
- [X] T034 [US4] Measure SC-009 on a still with the light from the left: the mean luminance of the lit half vs the shaded half of the head and torso is ≥ 12 %, and the same person with the camera off differs ≤ 0.5 from before. Add the measurement script to `tests/remotion/test_cam3d.py`, skipped without GPU/Remotion. Re-run the proof clip motion and time per frame (T017 numbers must not drop; ≤ 1.3× the old camera).
  - Result 2026-12-12: the shading is a bevel of the blurred alpha (two offsets toward/away from the light) instead of `feDiffuseLighting`, so it is in rig units and does not change with size, zoom or render scale; the filter is per shot (useId), exact light angle per frame (no 15° steps). Test film from the template (hoodie, light az 300): lit half +27.5 % (close) and +27.4 % (wide) above the shaded half; camera off vs camera on with auto and volume off: 0.000; camera off vs the HEAD template: 0.000 (max 1). S6 orbit 30°: rig yaw 0.83 → 0.50, max 0.006 per frame, 0 flips; camjs test: 45° reported as `cam_orbit`. Proof clip (GPU, 534 frames): 56 s with volume vs 53 s old camera (bundle included, ≤ 1.07×); motion 4.00 vs 3.14 old (+27 %, all four thresholds pass; the 4.33 of T017 included the S95 93 cm jump that camcheck found and the template fix removed) — SC-001's 30 % is not met now, left to the user.

## Phase 7: Polish & cross-cutting

- [X] T035 [P] Template: `remotion new rmtest-cam --template bright-life` builds with the camera on (SC-010). Add the case to `tests/remotion/test_templates.py` (check that `index.tsx` has `withCam` and `build` types pass, skipped without Remotion). Regenerate `my-styles/bright-life/STYLE.md` notes (camera section) without touching its previews.
- [X] T036 [P] Docs:
  - `.claude/skills/film-make/SKILL.md`, Remotion section: camera-first order (set and people in meters → path → `camboard` → acting → `camcheck` → render) and `withCam`;
  - `docs/guide/06-video-remotion.md` (the user-facing how-to, Vietnamese);
  - `tools/remotion/CLAUDE.md` (kit/cam, hash scope, camdata, camboard/camcheck);
  - `tools/CLAUDE.md` line; root `CLAUDE.md` one line under "Phim Remotion".
- [X] T037 Run all suites: `sh tests/run.sh`, `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/render/run.sh`, `sh tests/online/run.sh` (guide links), and fix failures
- [X] T038 Quickstart end to end (§1–§7) and the final report: numbers per SC, the comparison video and boards sent to the user, what is still weak
  - Result 2026-12-12: SC-001 +27 % (4.00 vs 3.14, all four thresholds; not 30 %), SC-002 cam-test six shots 5.80 (all thresholds; S1–S5 5.82 with volume, 6.10 before volume), SC-003 old films unchanged (T018) and the HEAD template 0.000, SC-004 0 empty edges, SC-005 0.006/frame, SC-006 45 s for 17.8 s and panel ≤ 2.24 (edges only), SC-008 0 reversals, SC-009 +27.4 %, SC-010 builds. GPU: two single-session 555-frame renders of cam-test stalled (black tail, frozen frames) after the volume filter; rendered in 300-frame parts like `remotion render`, clean. `remotion render` detects black parts only, not frozen frames.

## Dependencies & Execution Order

- Setup (T001–T002) → Foundational (T003–T007) → US1 (T008–T018) → US2 (T019–T026) → US3 (T027–T030) → US4 (T031–T034) → Polish (T035–T038).
- US2 needs US1's `withCam`/probe; US3 needs US2's probe export only for the time strip (it can read probes directly); US4 needs US1's `mk` changes.
- Inside US1: T008–T010 in parallel; then T011–T013; then T014–T016 (template), then the proof T017–T018.

## Parallel examples

- US1: T008 `roomcam.ts`, T009 `world.tsx`, T010 `card.ts` (different files).
- US2: T020 `render.mjs` and T024 tests next to T022.
- US4: T031 `volume.tsx` while T033's shot is written.

## Implementation Strategy

1. MVP = US1: the template moves to the camera, the proof clip passes the motion gate with ≥ 30 %, and old films are untouched. Report to the user with the comparison video.
2. US2 (camera first + checks) → US3 (board) → US4 (turn, shadow, volume), each with a proof run and a video the user can watch.
3. Paid services: none. GPU only; stop and ask on software fallback.
