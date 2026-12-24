# Implementation Plan: fframes render path for Remotion films

**Branch**: `082-fframes-render` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/082-fframes-render/spec.md`

## Summary

A Remotion film with `film.json → "renderer": "fframes"` keeps its kit and shots unchanged, but its **video** jobs are
drawn without Chrome: Node renders each frame of the film's composition to markup (React on the server, through the
`<Thumbnail>` of `@remotion/player`), a converter turns the markup into one standalone SVG per frame, and a small Rust
program of the studio (`tools/fframes/`, built on fframes 1.5.0 with Skia on Vulkan) draws the SVGs on the NVIDIA GPU
on the Windows side and encodes H.264, one clip per shot so every shot starts on a key frame. The seam is
`tools/remotion/engine.py`: `browser()` and `run()` route the film's `video` jobs to the new path; stills, boards,
camera data and design sheets stay on Remotion; the `audio` job becomes an ffmpeg mix of the timeline's voice, effects
and music when the film's code plays no `<Audio>` of its own (else the Remotion audio pass, which draws nothing). So
`remotion render`, `fix`, `part` and `master --from-parts` work unchanged on top (`fixer.py`, `partvideo.py`).

## Technical Context

**Language/Version**: Python 3.12 (studio CLI), Node 22 + TypeScript (frame markup, bundled with esbuild), Rust 1.100
stable msvc (the drawing program, built on the owner's Windows side)

**Primary Dependencies**: fframes `=1.5.0` and fframes_skia_renderer `=1.5.0` (`vulkan`, `cli` features; MIT),
FFmpeg 9.0.2 shared build for Windows (BtbN, GPL; the owner downloads it), react-dom/server and @remotion/player
4.0.530 (already pinned in `tools/remotion/package.json`), esbuild (already present), ffmpeg in WSL (mix, concat,
splice: already used)

**Storage**: files: per part a temporary folder of gzipped SVG frames on the Windows disk (`<win_dir>\jobs\<film>\<part>`,
`win_dir` default `%LOCALAPPDATA%\claude-utube\ff`), removed after the part; fonts in `<win_dir>\fonts`; render records in the film's `out/build.json` as today
(new fields `path`, `gpu`, `stages`)

**Testing**: pytest under `tests/remotion/` (converter, routing, audio mix command, checks, fake drawing program like
`rmfake.py`); `cargo test` for the Rust program's job parsing; live GPU runs in `quickstart.md`

**Target Platform**: the owner's Windows 11 + WSL2 machine with an NVIDIA GPU (Vulkan only on the Windows side);
other machines keep Remotion

**Project Type**: CLI tools of the studio (`sh bin/studio remotion …`, new `sh bin/studio fframes …`)

**Performance Goals**: SC-001 ≥ 3× faster than Remotion on coin-flip 6400–6699 (probe: 26 s vs 110 s); SC-002 whole
coin-flip in < ⅓ of the Remotion time

**Constraints**: GPU only (refuse a software/CPU Vulkan device); no system software installed by the studio; the
film's code unchanged; output names, frame counts and splice points as today; temp SVGs bounded to one part at a time
(a whole film's SVGs are ~13 GB raw)

**Scale/Scope**: films up to ~30,000 frames (16 min); ~450 KB SVG per heavy frame (~45 KB gzipped)

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Status |
|---|---|---|
| I Spec is the source | spec 082 with clarification; plan follows it | Pass |
| II No guessing | the one open bar (SSIM) answered by the owner (A); other unknowns resolved by measurement in research.md | Pass |
| III MVP first | P1 = whole render on the new path (US1); fix/parts (US2) and look parity check (US3) after | Pass |
| IV Measured | SC-001…007 numeric; live runs in quickstart; SSIM/LUFS measured | Pass |
| V Simple | one seam (`engine.run`), one converter, one Rust program; no new step, no new UI | Pass |
| VI Library untouched | lemo-opuscar untouched; fframes used at a pinned version, not modified | Pass |
| VII Engines | **amendment needed**: VII says Remotion films are "drawn by Chrome on the GPU". This is not a fourth engine (same React code, same films, same commands); the wording becomes "drawn on the GPU by Chrome or by fframes". MINOR bump via `/speckit-constitution` (task in Phase 2) | Pass with amendment |
| Copyright / third-party | fframes MIT and FFmpeg (GPL build, used as a separate program's libraries on the owner's machine, not distributed by the studio) go into `CREDITS`; fonts are OFL | Pass |
| System software | Rust, MSVC Build Tools, LLVM, FFmpeg shared build are installed by the owner (done on 2026-12-24); `fframes status` checks and prints how to install; the studio installs nothing | Pass |
| GPU-only rule (memory, specs/044) | the drawing program reads the Vulkan device type and refuses CPU/virtual devices; exit code 3 as `remotion render` today | Pass |

Re-check after Phase 1: unchanged (no new engine, no new system install, no lib change).

## Project Structure

### Documentation (this feature)

```text
specs/082-fframes-render/
├── spec.md
├── plan.md              # this file
├── research.md          # Phase 0
├── data-model.md        # Phase 1
├── quickstart.md        # Phase 1
├── contracts/
│   ├── cli.md           # studio commands and exit codes
│   └── ffjob.md         # the job file and the JSON lines of the drawing program
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
tools/fframes/                  # new: the studio's drawing program (Rust crate "studio-ff") + its CLI
├── Cargo.toml                  # fframes =1.5.0, fframes_skia_renderer =1.5.0 (vulkan, cli), ash, flate2, serde_json
├── src/main.rs                 # job file in → per-clip H.264 out (bt709, crf 16), JSON lines, GPU check, stills
├── ff.py                       # Python side: config, status (parts present?), build (cargo on Windows), run a job
└── CLAUDE.md                   # how it is built and called

tools/remotion/
├── engine.py                   # route video jobs of "renderer": "fframes" films; browser() reports the path
├── ffpath.py                   # new: stage bundle → Node frames → transfer → studio-ff → concat; audio mix
├── svg/entry.tsx, build.mjs    # new: Node frame markup (Thumbnail + renderToStaticMarkup), worker threads
├── svg/tosvg.mjs               # new: markup → standalone SVG (div → g, transform origin, blend, opacity, CSS
│                               #      filter, feDropShadow expansion), refuses what it cannot convert
├── cli.py                      # `remotion ffcompare <film>` (US3)
└── CLAUDE.md                   # the fast path

bin/studio                      # `fframes status|build|config` → tools/fframes/ff.py
tests/remotion/test_ffpath.py   # converter, routing, audio mix, checks, fake drawing program
tests/remotion/run.sh           # adds the new test file
docs/guide/<Remotion video>.md  # how to turn it on (FR-013)
CREDITS                         # fframes (MIT), FFmpeg build (GPL) (FR-012)
.specify/memory/constitution.md # VII wording (FR-012)
```

**Structure Decision**: the drawing program is a separate small crate under `tools/fframes/` built on the Windows
side (like the AE scripts under `tools/ae/` are run by AE on Windows); everything else lives next to the Remotion code
it serves, behind the existing `engine.run` seam.

## Complexity Tracking

| Addition | Why Needed | Simpler Alternative Rejected Because |
|---|---|---|
| A Rust program of the studio (new language in the repo) | fframes is a Rust library; it needs a host program that reads our SVGs and encodes per shot | Using an fframes example as is: no per-shot clips, no GPU type check, no bt709, frames from a fixed folder only |
| Drawing on the Windows side, called from WSL | WSL has only software Vulkan; the NVIDIA Vulkan driver exists only on Windows (measured) | Drawing in WSL: CPU only, against the GPU-only rule |
| Gzipped SVG frames on the Windows disk, one part at a time | the SVGs of a whole film are ~13 GB; the probe's 300 frames were 132 MB | Piping frames over stdin: fframes asks frames by index in parallel; files per part are simple and bounded |
