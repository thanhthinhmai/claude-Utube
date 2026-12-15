# Implementation Plan: A 3D camera and 3D layout for Remotion films

**Branch**: `065-remotion-camera` | **Date**: 2026-12-12 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/065-remotion-camera/spec.md`

## Summary

Give Remotion films a real camera: a pinhole camera in meters (position, turn, tilt, lens, focus) that draws the set and the people, joined into smooth paths per scene, with a four-panel review board, people that turn with the camera and get volume shading. The working prototypes on this branch become kit code:
- `films/cam-test/episode/parts.tsx`: projection, Catmull-Rom path, depth blur, flats, `camWorld`.
- `films/cam-test/episode/review.tsx`: the four-panel board.
- `films/bright-life-cam/episode/scene.tsx`: `placeCam` for the existing rooms, and the automatic mode sized by the room's depth.

All new kit code lives in a new folder `tools/remotion/kit/cam/`, imported as `'../../engine/cam'` and not re-exported from the kit's `index.ts`. No existing kit file changes, and the kit hash of a film counts `cam/` only when the film imports it. Old films therefore keep their frames and their render reuse: no full re-render is forced (research R1). The `bright-life` template moves to the camera, so new films opened from it have it on.

## Technical Context

**Language/Version**: TypeScript 5 / React 18 (Remotion 4.0.530, SVG at 1920×1080); Python 3.10+ for the CLI and checks; Node 20 for `render.mjs`.

**Primary Dependencies**: Remotion 4.0.530 (pinned), esbuild (already in `tools/remotion/node_modules`, used only by tests to run the camera maths in Node), ffmpeg (edge check on frames), numpy and Pillow from `tools/.venv` (edge check).

**Storage**: files: film `episode/*.tsx`, `episode/index.tsx` camera options, `out/camera.json` (probe export), `out/camboard.mp4`, `.check/camera.json` (check results).

**Testing**: `sh tests/remotion/run.sh` (unittest). New tests bundle `kit/cam/*.ts` with esbuild and run assertions in Node; Python tests for the checks and hashing. Real runs (GPU) in `quickstart.md`.

**Target Platform**: WSL2 / Linux with GPU Chrome (headful on WSLg), and the desktop app core (same CLI).

**Project Type**: CLI + shared render kit inside the studio repo.

**Performance Goals**: no slower than 1.3× the old camera per frame on the proof clip; review board of a 20 s film in ≤ 3 min (SC-006).

**Constraints**:
- Old films: frame-identical (SC-003), with no forced full re-render (kit hash unchanged for them).
- Pure functions of `t` (no state, no `Math.random`).
- Calm camera rules (no shake, eased, push 10–15 %).
- GPU render only (stop on software fallback, exit 3).
- No AI images or video (constitution VII).

**Scale/Scope**: films of up to ~260 shots and 18 000 frames (`sneeze-jump`). Probe export and checks are linear in frames: sample every frame for checks and every 2nd frame for the board graph.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
|---|---|---|
| I. Spec is the source of truth | spec.md approved before code; technology only here | ✓ (spec waits for the user's approval of spec + plan before implement) |
| II. No guessing | two clarifications asked and recorded (template default on, volume shading) | ✓ |
| III. MVP first | US1 (camera + rooms + auto mode) works alone and is proven on the `bright-life` proof clip | ✓ |
| IV. Measurable | SC-001…SC-010 are numbers (motion meter, pixel diff, px, %, minutes); tests + real GPU runs + viewing the clip | ✓ |
| V. Simple | one new kit folder; reuses prototypes; one Complexity entry (room functions patched during a shot render) | ✓ with justification |
| VI. Library untouched | nothing in `lib/` | ✓ |
| VII. Engines | stays inside the Remotion engine; no AE in Remotion films; no AI image/video ("bridge" shots out of scope); Remotion version unchanged | ✓ |
| VIII. Style by measurement | thresholds come from the measured test films (motion meter); no new style learning | ✓ |
| IX. Spec-kit for software | this is kit + CLI work; films use the film-make flow | ✓ |

Post-design re-check (after Phase 1): unchanged, all ✓. The kit-hash scoping (R1) keeps the specs/050 reuse rules true for old films.

## Project Structure

### Documentation (this feature)

```text
specs/065-remotion-camera/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── kit-api.md        # TypeScript API of kit/cam (camera, paths, rooms, world, cards, volume, board)
│   ├── cli.md            # remotion camboard | camcheck, render.mjs "camdata" job
│   └── camera-json.md    # out/camera.json (probe export) and .check/camera.json
└── tasks.md              # /speckit-tasks
```

### Source Code (repository root)

```text
tools/remotion/kit/cam/          # NEW, imported as '../../engine/cam' (not in kit/index.ts)
├── index.ts                     # re-exports of the folder
├── cam3d.ts                     # Cam3, project(), near clip, blurOf(), lens <-> fov
├── path.ts                      # CamKey, camPath(), pathAt() (monotone cubic per channel: no overshoot), window()
├── roomcam.ts                   # roomWorld() declaration, useRoomCam()/applyRoomCam() for makeRoom rooms, autoCam()
├── world.tsx                    # Shoot (camera context), Ground, Wall, Box3, Billboard, SkyBand: sets in meters
├── card.ts                      # cardPose(): place, scale, depth, turn (yaw/back) of a person from the camera
├── volume.tsx                   # VolumeDefs + <Volume> (light/dark sides from the main light), floor shadow
├── mode.tsx                     # CamMode context, withCam(def, opts): camera options + Cam/CamData compositions
├── probe.ts                     # Probe type; shots attach .probe(t, len, f); collect() for the board and export
└── board.tsx                    # four-panel review board (from films/cam-test/episode/review.tsx)
tools/remotion/root/Root.tsx     # registers <Id>Cam and <Id>CamData when the episode def has them
tools/remotion/render.mjs        # new job kind "camdata": renders one frame, captures console JSON
tools/remotion/film.py           # kit_files(doc): cam/ counted only when the film imports engine/cam
tools/remotion/camcheck.py       # NEW: rules of FR-009 on out/camera.json + edge rule on frames
tools/remotion/cli.py            # remotion camboard | camcheck
my-styles/bright-life/remotion/episode/{scene.tsx,index.tsx}   # template moved to the camera (mk uses autoCam, paths, cards, volume)
my-styles/bright-life/STYLE.md   # notes the camera (regenerated text)
tests/remotion/test_cam3d.py     # esbuild + node: projection, clip, path, roomcam identity, autoCam bounds, card turn
tests/remotion/test_camcheck.py  # rules on fake camera.json; kit hash scoping; template opens with camera on
.claude/skills/film-make/SKILL.md, docs/guide/06-video-remotion.md, tools/remotion/CLAUDE.md, tools/CLAUDE.md, CLAUDE.md
```

**Structure Decision**: a self-contained `kit/cam/` folder keeps the 3D camera additive: old films are not affected by its code or its hash. The template, not the kit, decides how its shot factory (`mk`) uses the camera, as the kit API contract requires.

## Complexity Tracking

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| `applyRoomCam` replaces a room's `P`, `Q`, `s` and `vp` while one shot renders, and restores them when the next shot starts | The existing sets (cafe, street, office…) call `CAFE.P(...)` on module-level room objects. Patching the room lets ~20 sets in templates move with the camera with no redrawing (FR-004, SC-007). It is safe because Remotion draws one shot per frame per tab and React renders a shot's subtree before its sibling. A test checks that the room is restored. | Passing a camera to every set component means editing every set of every template (hundreds of `r.P` calls). A React context read inside `P` would need hooks in plain functions. |
| Kit hash scoped per film (`cam/` counted only when imported) | Without it, adding `kit/cam/` changes every film's kit hash, so specs/050 would force a full re-render of every old film at its next fix (3–4 h for a 10 min film) | Leaving the hash global costs hours per old-film fix. Copying the camera into each film breaks "one kit". |
