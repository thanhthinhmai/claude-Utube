---
description: "Tasks for 082: fframes render path for Remotion films"
---

# Tasks: fframes render path for Remotion films

**Input**: `specs/082-fframes-render/` (spec.md, plan.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: required by constitution IV (automated tests for the logic, measured live runs for picture and sound).

## Format: `[ID] [P?] [Story] Description`

## Phase 1: Setup

- [X] T000 Amend `.specify/memory/constitution.md` principle VII before any code (Remotion films are drawn on the GPU by Chrome or by fframes, chosen per film in `film.json`; fframes pinned and unmodified; the owner installs its toolchain), MINOR version bump with a history line, via `/speckit-constitution`
- [X] T001 Create the crate `tools/fframes/` (`Cargo.toml` with `fframes = "=1.5.0"`, `fframes_skia_renderer = { version = "=1.5.0", features = ["vulkan", "cli"] }`, `ash`, `flate2`, `serde`, `serde_json`; `[profile.release]`; empty `src/main.rs`) and `tools/fframes/CLAUDE.md` (how it is built on Windows and called from WSL, research R1/R9)
- [X] T002 [P] Add `tools/remotion/svg/` with `build.mjs` (esbuild bundle of `<rm>/src/episodes` for Node: `platform: 'node'`, `preserveSymlinks: true`, aliases for react, react-dom, remotion, @remotion/player to `tools/remotion/node_modules`, `@remotion/google-fonts*` and `@remotion/fonts` → a no-op `loadFont` stub `svg/fontstub.ts`; output `<rm>/.ffbundle/<bundle key>/frames.cjs`) per research R2
- [X] T003 [P] Add `fframes)` to `bin/studio` → `python3 tools/fframes/ff.py "$@"`, and `.studio/fframes.json` to the ignore list (data-model "fframes config")

## Phase 2: Foundational (blocks every story)

- [X] T004 Write `tools/remotion/svg/tosvg.mjs`: markup → standalone SVG (research R3), taking the composition's `width`/`height` (never a fixed 1920 × 1080: background rect, transform origin and root `viewBox` use them): drop the Player's 3 wrapper divs (outer `position:relative` with `opacity:0`), `<div>` → `<g>` with `background-color` → full-frame `<rect>`, CSS `transform` translate/translateX/translateY/scale/rotate about the frame centre, `opacity`, `mix-blend-mode`, CSS `filter` on a div → `style="filter:…"` on the `<g>`; known layout keys ignored (`position, inset, top, left, right, bottom, width, height, display, flex-direction, pointer-events, overflow`); `color-interpolation-filters="sRGB"` added to every `<filter>` holding `feDropShadow` (research R5); any other CSS key, `<img>`, `<video>`, `<foreignObject>`, `<span>` or text directly in a div → throw `{unsupported, element, property}`
- [X] T005 Write `tools/remotion/svg/entry.tsx`: `node frames.cjs <from> <to> <outdir> [--workers N] [--id <comp>]` renders `renderToStaticMarkup(<Thumbnail component={ep.Main} frameToDisplay={f} compositionWidth compositionHeight durationInFrames fps noSuspense />)` per frame, converts with `tosvg.mjs`, writes `f<NNNNNN>.svg.gz` (zlib gzip) into `<outdir>` (`<win_dir>\jobs\<film>\<part>\svg` seen from WSL), splits the range over `worker_threads` (default `min(8, cores-2)`), prints one JSON line `{"frames": n, "ms": t}` or `{"error", "frame", "shot"?, "unsupported"}` and exits 1
- [X] T006 Write `tools/fframes/src/main.rs`: `probe` (ash: enumerate Vulkan devices, first device name/type/api; not `DISCRETE_GPU`/`INTEGRATED_GPU` → exit 3; `STUDIO_FF_FAKE_DEVICE=cpu|none` honoured) and `run <job.json>` per `contracts/ffjob.md`: a `Video` whose `render_frame` inflates `<frames>\f<n:06>.svg.gz` into `Svgr { value }` (runtime tree, no `compile-time-svgtree`), a `MediaProvider` whose `populate_font_source` loads the `fonts` folder (research R4, `load_system_fonts: false`), `EncoderOptions { preferred_encoder: "libx264", color_matrix: YuvMatrix::Bt709, codec_params: crf/preset }` (research R6), one render per clip with `frame_range` (one clip per video job, research R6 as measured), logger `Silent`, JSON lines `{"gpu"}`, `{"done","frames","seconds"}`, `{"ok": true}` / `{"error","frame"}`; `still` mode writes one PNG
- [X] T007 Write `tools/fframes/ff.py`: config read/write (`.studio/fframes.json`: `win_dir`, `ffmpeg_dir`, `libclang`, `cargo`, `built`), Windows path helpers (`/mnt/c/...` ↔ `C:\...`, via `wslpath`), `status()` per `contracts/cli.md` (windows, gpu via `studio-ff.exe probe`, ffmpeg 9.0.x DLLs, cargo, msvc, llvm, binary up to date by `src_hash` of `tools/fframes/src` + `Cargo.toml` + `Cargo.lock`, fonts), `build()` (copy sources to `<win_dir>\src`, `cmd.exe /c` cargo with `FFMPEG_DIR`/`LIBCLANG_PATH`, copy exe + FFmpeg DLLs to `<win_dir>\bin`, record `built`), `fonts()` (fetch Bricolage Grotesque 600/700/800, Fragment Mono 400, Kalam 400/700 TTF from the Google Fonts CSS API into `<win_dir>\fonts`), `run_job(job) -> iterator of JSON lines` (or `STUDIO_FF_FAKE` script), CLI `status|config|build|fonts` with exit codes 0/2/3/4; never installs anything
- [X] T008 [P] Write `tests/remotion/test_ffsvg.py` (runs `node` on `tosvg.mjs` through a tiny harness `tests/remotion/ffsvg_harness.mjs`): wrapper divs dropped; background rect; `translate(10px, 5px) scale(1.02)` → centre-origin transform; blend and opacity kept; div CSS filter moved; `feDropShadow` filter gets sRGB; unknown CSS key / `<img>` / `<span>` → error naming it; output parses as XML
- [X] T009 [P] Write `tests/remotion/test_ffconfig.py`: `ff.py status` with a fake config and `STUDIO_FF_FAKE` probe: every part missing is named with its install hint (exit 4); CPU device → exit 3; all present → exit 0; `src_hash` change → "rebuild"; no command installs (no `winget`/`apt` in any subprocess call: assert via a recording fake)

**Checkpoint**: frames can be made in Node and drawn by `studio-ff.exe` by hand (`fframes status` ✓).

## Phase 3: User Story 1 — render a whole film the fast way (P1) 🎯 MVP

**Goal**: `remotion render` of a `"renderer": "fframes"` film writes the master with sound through the fast path.
**Independent test**: quickstart US1 on `coin-flip-ff`; unit tests with the fake drawing program.

- [X] T010 [US1] `tools/remotion/film.py`: `renderer(doc)` reads `film.json → renderer` (`"remotion"` default, `"fframes"`, other → `RmError("bad")`); `hashes()`/`build_record` untouched
- [X] T011 [US1] Write `tools/remotion/ffpath.py`: `available()` (False when not Windows + WSL: no `/proc/sys/fs/binfmt_misc/WSLInterop` or no `cmd.exe`; then the caller uses Remotion and logs "fast path not available on this machine: rendering with Remotion", spec US1 scenario 5); `lock(doc)` (`<win_dir>\lock` with film, WSL pid, time; a second job refuses with "a fast-path render is running (<film>)", a lock whose pid is gone is taken over; released in `finally`); `check(doc)` (runs `ff.status()`, raises `RmError("deps"|"software")` with the named parts, < 30 s, before any drawing: SC-006); `bundle(doc)` (stage.build + `svg/build.mjs`, cached by `engine.bundle_key`); `video(doc, job)` for one `{"from","to","out","keys","scale"}` job: frames from→to via `frames.cjs` into `<win_dir>\jobs\<film>\<part>\svg`, clips split at `keys` (shot starts), `studio-ff.exe run`, one clip for the job's frames (no key frames forced inside: research R6) written straight to `job["out"]`, check frame count, remove the job folder, return `{"done", "frames", "stages"}`; an `unsupported` error → `RmError("check", "<shot>: <element/property> cannot be drawn by fframes")`
- [X] T012 [US1] `tools/remotion/ffpath.py`: `sound(doc, out)` per research R8: `F.audio_cacheable(doc)` → ffmpeg `amix` of timeline `voice`/`sfx`/`music` at `voiceVol`/`sfxVol`/`musicVol` (default 1), `normalize=0`, 48 kHz stereo AAC, `-t total/fps`; else `None` (the caller runs the Remotion audio pass)
- [X] T013 [US1] `tools/remotion/engine.py`: `browser(doc=None)`: for a fframes film on a machine where `ffpath.available()` is False → the Remotion browser plus the notice; otherwise call `ffpath.check(doc)` and return `{"browser": "", "gl": None, "renderer": <gpu name>, "path": "fframes"}`; `run(doc, jobs, br, …)`: when `br.get("path") == "fframes"`, `video` jobs go to `ffpath.video`, `audio` jobs to `ffpath.sound` (fallback: the Remotion audio pass with `engine.browser()` of Remotion), `still`/`camdata` and any other `comp` stay on Remotion; on_line called with the same `{"done","frames"}` lines
- [X] T014 [US1] `tools/remotion/fixer.py`: `render()`, `fix()`, `render_part()` pass `doc` to `engine.browser(doc)`; the record gets `path`, `gpu`, `stages` (data-model); `reuse_plan()` returns `("all", [], "drawn by the other path")` when `rec.get("path", "remotion") != F.renderer(doc)`; log `path fframes · gpu <name>` at the start and `stages: …` at the end (FR-011)
- [X] T015 [US1] `tools/filmcheck/partvideo.py`: the part video uses `engine.browser(doc)` the same way (check how it calls `fixer.render_part`; no other change)
- [X] T016 [P] [US1] Write `tests/remotion/test_ffpath.py` with a fake `studio-ff` (`STUDIO_FF_FAKE`: writes ffmpeg colour clips of the asked lengths, like `rmfake.py`) and a fake `frames.cjs` (writes tiny SVGs): (a) film without `renderer` → Remotion path untouched, same calls as before (SC-007); (b) `"renderer": "fframes"` render → master with the timeline's frame count, record `path: "fframes"`, `gpu`, `stages`; (c) one clip per video job, part starts are key frames; a first fix on such a video uses splice.py's encode path and is frame-exact; (d) unsupported element → exit 1 naming the shot; (e) missing part → exit 4 before any frame; CPU device → exit 3, old raw untouched; (f) sound mix command built with the three files and volumes and the film length; film with `<Audio>` in a shot → Remotion audio pass; (g) a raw video drawn by Remotion is drawn again in full after switching (`reuse_plan`); (h) `available()` False → Remotion path with the notice; (i) a held lock with a live pid → refused, with a dead pid → taken over
- [X] T017 [US1] Add the new test files to `tests/remotion/run.sh`; run `sh tests/remotion/run.sh` (all green)
- [X] T018 [US1] Live (quickstart US1): `fframes config/fonts/build/status` on the owner's machine; copy coin-flip to `films/coin-flip-ff` with `"renderer": "fframes"`; `remotion render coin-flip-ff --fresh`; record time, frames, GPU; Remotion baseline from `remotion ffcompare coin-flip --bench` on 3 spread 300-frame ranges scaled to the film's length (SC-002); loudness of both masters (SC-004); watch it: a contact sheet of dense frames across every cut of 3 chapters and a played check of the master (constitution IV, continuity); write the numbers into `specs/082-fframes-render/HANDOFF.md`

**Checkpoint**: a whole film renders on the fast path; other films unchanged.

## Phase 4: User Story 2 — fix a few shots and splice (P2)

**Goal**: `remotion fix`, `part`, `master --from-parts` on the fast path, frame-exact.
**Independent test**: quickstart US2.

- [X] T019 [US2] `tools/remotion/ffpath.py`: a job list of several shot jobs (`fix` sends one job per shot) runs in one `studio-ff.exe run` (clips = the jobs), one Node pass over the union of frames (GPU and fonts set up once)
- [X] T020 [P] [US2] Extend `tests/remotion/test_ffpath.py`: fix S2 on a fake fframes film → only S2's frames differ after decode (frame hashes), `.prev` kept, `exact` as from `splice.py`; part render + `master --from-parts` → frame count and shot starts as the timeline
- [X] T021 [US2] Live: change two shots of `coin-flip-ff`, `remotion fix coin-flip-ff <S>,<S>`, compare frame hashes old/new raw (SC-005); note in HANDOFF.md

## Phase 5: User Story 3 — same look as Remotion (P3)

**Goal**: `remotion ffcompare` proves the look bar (SSIM min 0.97, median 0.98, no halo).
**Independent test**: quickstart US3 on coin-flip and paper-plane.

- [X] T022 [US3] `tools/remotion/cli.py`: `remotion ffcompare <film> [--frames 30] [--at …] [--bench A:B]` (contracts/cli.md): picks frames spread over the shots (key frames), Remotion stills on the GPU from the current code (`engine.run` still jobs), fframes stills (`studio-ff.exe run` in still mode), SSIM per frame with ffmpeg, `out/ffcompare/report.json` and `sheet.jpg` (Remotion left, fframes right); `--bench` renders A..B both ways and prints both times and the ratio; exit 1 below the bar
- [X] T023 [P] [US3] Extend `tests/remotion/test_ffpath.py`: ffcompare with fake stills → report fields, bar logic (0.969 fails, median 0.979 fails, 0.97/0.98 passes), sheet written
- [X] T024 [US3] Live: `remotion ffcompare coin-flip --frames 30 --bench 6400:6699` and `remotion ffcompare paper-plane --frames 30`; if a frame is below the bar, find the element (crop sheet), fix in `svg/tosvg.mjs` (research R5 extension), re-run until it passes (SC-001, SC-003); look at the sheet for halos; note numbers in HANDOFF.md

## Phase 6: Polish & cross-cutting

- [X] T025 Re-read the amended principle VII (T000) against what was built; adjust its wording if the build changed anything
- [X] T026 [P] `CREDITS`: fframes and fframes_skia_renderer 1.5.0 (MIT, Dmitriy Kovalenko), Skia (BSD-3, prebuilt by rust-skia), FFmpeg 9.0.2 shared build (GPL, BtbN; on the owner's machine, not distributed), fonts already listed (check Fragment Mono, Kalam, Bricolage: OFL)
- [X] T027 [P] `tools/remotion/CLAUDE.md` and `tools/CLAUDE.md`: the fast path (film.json key, commands, what stays on Remotion, GPU only); root `CLAUDE.md` one line under "Phim Remotion"
- [X] T028 [P] `docs/guide/` (the Remotion video article): how to turn the fast path on, what to install once, `fframes status`; run `sh tests/online/run.sh` (test_guide checks commands)
- [X] T029 Run every suite named in CLAUDE.md that the change touches (`sh tests/run.sh`, `sh tests/remotion/run.sh`, `sh tests/online/run.sh`, `sh tests/filmcheck/run.sh`) and report pass/fail with output
- [X] T030 Converge check against spec SC-001…SC-007 in `specs/082-fframes-render/HANDOFF.md` (passed / partly / failed, with the measured numbers)

## Dependencies & execution order

- Phase 1 → Phase 2 → US1 (MVP) → US2 → US3 → Polish. US3's `ffcompare` needs only Phase 2 and could run in parallel
  with US1 once T006/T007 are done; the live SC-003 check (T024) is wanted before films are delivered with the path.
- Inside Phase 2: T004 → T005 (entry uses the converter); T006 and T007 independent of T004/T005; T008 after T004;
  T009 after T007.
- T013 needs T011/T012; T014/T015 need T013; T016 needs T011–T014.

## Parallel examples

- Phase 1: T002 and T003 alongside T001.
- Phase 2: T006 (Rust) alongside T004/T005 (JS); T008 and T009 as soon as their code exists.
- Polish: T026, T027, T028 together.

## Implementation strategy

1. MVP = Phase 1 + 2 + US1 (T001–T018): a whole film on the fast path with sound, others unchanged. Stop and report
   the live numbers (SC-002, SC-004, SC-006, SC-007).
2. US2 (fix/parts) next, then US3 (look parity; required before delivering a film made with the path).
3. Polish: constitution, CREDITS, docs, all suites.
