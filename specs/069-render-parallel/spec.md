# Feature Specification: Parallel Remotion render and fast self-check (069)

> Changed after measuring (research.md R1): tabs in one browser gave no speed; the render draws several parts at once, each in its own browser ("workers").

**Feature Branch**: `069-render-parallel` · **Created**: 2026-12-15 · **Status**: Draft · **Level**: Light
**Input**: "có dùng chrome vẽ SVG trên GPU được không?" → "ok làm đi": render Remotion films with several browser tabs at once on the GPU, and fix `selfcheck --pass all` being very slow on long films.

## Findings (2026-12-15, ifn-full: 351 shots, 16 min, 81 parts)
- `render.mjs` renders each part with `concurrency: 1`: one tab draws, the RTX 5060 sits at ~15 %, ~45 s per 300-frame part (≈ 1 h for the film). The machine has 12 cores, 48 GB RAM.
- `selfcheck --pass all` calls `_entry` per shot, and each call recomputes every shot's signature (`sigs`, ~2 min on ifn-full): 351 × 2 min ≈ 12 h. One `sigs` call + marking all shots took 2 min.
- Past trap: large SVG blur regions broke the WSLg GPU mid-render (black tile, frozen frames, exit 0). More tabs at once may make this more likely, so the default is chosen by a measured run, not assumed.

## User Scenarios & Testing

### User Story 1 - Faster GPU render (Priority: P1)
The owner renders a long Remotion film; the studio draws a part with several tabs at once on the GPU, so the film is ready in well under the time it took before, with the same pictures.

**Independent Test**: render the same frame range of a film with 1 tab and with N tabs: frames match (same pixels within encoder noise), time drops, no black or frozen frames.

**Acceptance Scenarios**:
1. **Given** a setting of N workers, **When** a film renders, **Then** N parts are drawn at once and the log line shows `workers N`.
2. **Given** no setting, **When** a film renders, **Then** the studio uses the measured default.
3. **Given** a render that falls back to software, **Then** it still stops (exit 3) as before.

### User Story 2 - Self-check pass on long films in seconds-to-minutes (Priority: P1)
`remotion selfcheck <film> --pass all` (or a chapter, or a list) finishes in about the time of one signature pass, not one per shot.

**Independent Test**: on a film with many shots, `--pass all` computes signatures once (counted in a test).

### Edge Cases
- N larger than the number of parts or shots: only as many browsers as groups.
- A part fails in one worker (browser crash): the other workers finish their parts; the error is raised after; the failed part is redrawn on the next run (parts resume).
- `fix` and stills keep working (stills ignore tabs).

## Requirements
- **FR-001**: The number of browsers drawing video parts at once (workers) MUST be settable per machine (`sh bin/studio config render-workers <n>`, stored with the render config) and by `STUDIO_RM_WORKERS` for one run; 1..6.
- **FR-002**: `render` MUST draw its parts with that many browsers at once and `fix` its shots split into that many groups; the log MUST print the worker count.
- **FR-003**: The default MUST be the value chosen after a measured run on a real film (frames compared with 1 tab, black/freeze scan, time), recorded in research.md.
- **FR-004**: `selfcheck --pass` MUST compute signatures once per command, whatever the number of shots.
- **FR-005**: Old behaviour otherwise unchanged: same encoder settings, same key frames, GPU required.

## Success Criteria
- **SC-001**: On ifn-full, a 3-part range renders at least 2× faster with the default worker count than with 1, with no black or frozen frames and frames matching the 1-worker render (PSNR ≥ 40 dB).
- **SC-002**: `selfcheck ifn-full --pass all` finishes in under 4 min (was > 30 min, unfinished).
- **SC-003**: `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh` pass.

## Assumptions
- Each worker is its own node + browser process (own GPU process); Remotion's `concurrency` (tabs) stays 1 (no gain, research R1).
- Making `sigs` itself faster is out of scope unless trivial.
