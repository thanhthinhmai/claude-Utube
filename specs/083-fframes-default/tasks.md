---
description: "Tasks for 083: fframes as the default renderer for new Remotion films"
---

# Tasks: fframes as the default renderer for new Remotion films

**Input**: `specs/083-fframes-default/` (spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: required by constitution IV (automated tests for logic; live runs for picture, speed, installer).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T000 Amend `.specify/memory/constitution.md` principle VII to 4.3.0 (research R7): new Remotion films default to the fast path where the machine can use it (Windows + WSL, NVIDIA GPU); the Windows app ships studio-ff with an LGPL FFmpeg (NVENC); a hand build stays possible; stills, Board, Design and code-played sound stay on Remotion; history line
- [X] T001 [P] Add `tools/fframes/bundle.lock` (BtbN `ffmpeg-n9.0-latest-win64-lgpl-shared-9.0` url, sha256, version; research R2)

## Phase 2: Foundational (blocks every story)

- [X] T002 `tools/fframes/src/main.rs`: job field `encoder` (`nvenc` default, `x264` allowed); NVENC = `preferred_encoder: "h264_nvenc"` with params `preset=p5, tune=hq, rc=vbr, cq=19, b=0, profile=high, bf=2, spatial-aq=1, g=<fps*2>`, `yuv420p`, BT.709 (research R1); unknown-encoder error names the encoder; `probe` also reports whether `h264_nvenc` opens (one 64×64 frame)
- [X] T003 `tools/remotion/ffpath.py`: jobs carry `encoder: "nvenc"`; `_path_rec` / the render record write `encoder`; `tools/remotion/fixer.py` `reuse_plan`: record `encoder` (absent → `x264` when `path == "fframes"`) differs from the current → `("all", [], "drawn by the other encoder")` (data-model)
- [X] T004 [P] Extend `tests/remotion/fffake.py` and `tests/remotion/test_ffpath.py`: job JSON holds `encoder: nvenc`; record has `encoder`; an x264 record → full redraw with that reason; a nvenc record → reuse as before
- [X] T005 Live NVENC probe on the owner machine (quickstart 1): `fframes build`, `remotion ffcompare coin-flip-ff --frames 30 --bench 6400:6699` (bars 0.97/0.98, ratio ≥ 3×), file size vs x264 within ±30 %, `remotion fix coin-flip-ff S20` → `exact: True`; tune `cq` once if the bars fail; note numbers in `specs/083-fframes-default/HANDOFF.md`

## Phase 3: User Story 1 - New Remotion films use the fast path by themselves (P1) MVP

**Goal**: `remotion new` (plain, `--whatif`, `--template`) records the machine default; the app's jobs get it too.
**Independent test**: quickstart 2–3.

- [X] T006 [US1] `tools/fframes/ff.py`: `default(cache=True) -> (renderer, reason)` from `status(probe_gpu=True)`, cache `.studio/fframes-check.json` 10 min keyed by config mtime (data-model); `STUDIO_MODE=online` or not WSL → `("remotion", "<why>")` without probing; `status` adds `default` and writes the cache
- [X] T007 [US1] `tools/remotion/film.py` `default_renderer()` (wraps `ff.default`, never raises: errors → remotion + reason); `tools/remotion/cli.py` `new` gets `--renderer fframes|remotion`, writes `film.json → renderer` on every new film (plain, `--whatif`, `--template`, `--from`), prints `renderer: …` (contracts/cli.md); `--renderer fframes` on a failing machine → exit 4, no film written
- [X] T008 [US1] `tools/remotion/cli.py`: `remotion renderer <film> [fframes|remotion]` (contracts/cli.md): show (renderer, last path/gpu/encoder/draw time from `out/build.json`) or set (same rules as op `renderer-set`, T014)
- [X] T009 [P] [US1] `tests/remotion/test_ffdefault.py`: new film on a passing fake machine → `fframes`; on a failing one → `remotion` + reason printed, exit 0; `--renderer` both ways; `--renderer fframes` failing → exit 4 and no folder; cache reused within 10 min and dropped when the config changes; online mode never probes; template save → new film: `renderer` from the machine, not the template (FR-013); a film with no `renderer` still renders on Remotion (FR-003); `remotion new` with a cold cache and a fake 3 s probe adds ≤ 5 s (SC-005)
- [X] T010 [US1] `tools/runner/agent.py`: the `remotion new` lines add `--renderer <x>` when the job input has `renderer`; `tools/studio/studio/api_online.py`: New film body `renderer` (only with `engine: "remotion"`, else 422) → job input; `GET /me` → `fframes: {ready, message}` from `ff.default()` (cached)
- [X] T011 [P] [US1] `tests/online/test_renderer.py`: New film with `renderer` → job input; non-Remotion + renderer → 422; `/me` has `fframes`; agent prompt contains `--renderer fframes`

## Phase 4: User Story 2 - The installer brings the fast path (P2)

**Goal**: the Windows app ships studio-ff + LGPL FFmpeg; the core finds it; updates never break a render.
**Independent test**: quickstart 6–7.

- [X] T012 [US2] `tools/fframes/ci-build.sh`: on a Windows runner (bash), fetch FFmpeg per `bundle.lock` (check sha256), `cargo build --release` with `FFMPEG_DIR`/`LIBCLANG_PATH`, collect `dist/ff/win/` (exe, the DLLs fframes links, `LICENSE-ffmpeg.txt`, `LICENSE-fframes.txt`, `ff-manifest.json` per data-model with sha256 per file, `src_hash` as `ff.py` computes it)
- [X] T013 [US2] `.github/workflows/desktop-release.yml`: job `fframes-win` (windows-latest, cache keyed by `hashFiles('tools/fframes/Cargo.lock','tools/fframes/src/**','tools/fframes/bundle.lock')`, save `dist/ff/win`); `installers` needs it and restores it on Windows (`fail-on-cache-miss`); `desktop.yml`: same job when `tools/fframes/**` changed; `desktop/electron-builder.yml` `win.extraResources` += `{from: ../dist/ff/win, to: ff}`
- [X] T014 [US2] `desktop/ffbundle.js` (pure logic) + call from `desktop/core.js` on start and after an update (Windows only): copy `resources/ff` → `%LOCALAPPDATA%\claude-utube\ff\bundle\<version>\` when absent or a sha256 differs, write `bundle.json` last (temp + rename), prune other `bundle\<v>` only when `<win_dir>\lock` names no live pid (research R3, FR-008); `desktop/test/ffbundle.test.js` (copy, check, bundle.json last, prune skipped while locked, missing resources = no-op)
- [X] T015 [US2] `tools/fframes/ff.py`: program order config `bin` (owner set) → `bundle.json` → `<win_dir>\bin`; `status` part `program: bundled <v> | hand-built <path> | missing`; with a bundled program the build parts (cargo, msvc, llvm, ffmpeg_dir) are not asked for; DLLs looked up next to the program; `tests/remotion/test_ffconfig.py`: the three orders, status lines, bundle without build tools passes
- [X] T016 [US2] `desktop/core-build/credits-check.py`: read `dist/ff/win/ff-manifest.json` when present, fail on any GPL licence or a name missing from `CREDITS`; `CREDITS`: the LGPL FFmpeg build (BtbN, version), nv-codec-headers (MIT), fframes/Skia lines kept; GPL FFmpeg line becomes "hand build only, not distributed"
- [ ] T017 [US2] Live: push the branch, the CI builds `fframes-win` and the Windows installer; install on the owner machine with the hand-built program set aside (`fframes config --bin ''`), `fframes status` → `program: bundled`, ready; render `firefly-path-ff` the fast way; the owner machine still has the build tools, so SC-004's "no build tools" is checked by `status` not asking for them (a clean machine run is up to the owner); note in HANDOFF.md

## Phase 5: User Story 3 - Choose and change the renderer on the app (P3)

**Goal**: form choice, film page switch, job page line.
**Independent test**: quickstart 4–5.

- [X] T018 [US3] `tools/filmcheck/edit.py`: op `renderer-set {renderer}` (data-model: Remotion films only; `not_ready` + reason when fframes fails; logged); `tools/studio/studio/filmsteps.py`: render/Video block gains `renderer` and `last {path, gpu, encoder, draw_s, at}` from `out/build.json`
- [X] T019 [US3] `tools/studio/studio/web/app.js`: New film → Remotion radio "Renderer: Fast (GPU name) | Remotion" with the machine default checked and the fast one disabled with `ME.fframes.message` when not ready; film page/job page: "Video drawn by fframes · RTX 5060 · 13 min" line and a switch button with the warning "the next render draws the whole video again" (no render started); `tools/studio/studio/apidocs/` entries for the new body field and op
- [X] T020 [P] [US3] `tests/ui/test_renderer.py`: op `renderer-set` both ways, refusal on a failing machine, non-Remotion refused, steps block shows `last`; `tests/online/test_apidocs.py` passes

## Phase 6: Polish

- [X] T021 [P] `docs/guide/06-video-remotion.md`: the default, how to see and switch it (app and `remotion renderer`), what the installer brings, hand build optional; `tools/fframes/CLAUDE.md`, `tools/remotion/CLAUDE.md`, `tools/CLAUDE.md`, root `CLAUDE.md` (one line), `desktop/CLAUDE.md` (bundle copy, CI job)
- [X] T022 Run `sh tests/run.sh`, `sh tests/remotion/run.sh`, `sh tests/ui/run.sh`, `sh tests/online/run.sh`, `sh tests/filmcheck/run.sh`, `cd desktop && npm test`; report pass/fail
- [X] T023 Converge against SC-001…SC-007 in `specs/083-fframes-default/HANDOFF.md`

## Dependencies
- T000 → everything. T002–T005 before US1 (the default must be the NVENC path). US1 → US3 (the app reuses `default`).
  US2 independent of US3; T017 needs T012–T016.

## Parallel examples
- After T003: T004 ∥ T006. In US1: T009 ∥ T011 once T007/T010 exist. In US2: T014 ∥ T015 ∥ T016.

## Implementation strategy
- MVP = Phases 1–3 (default on new films, owner machine with the hand build). Then US2 (installer, CI), then US3 (app).
