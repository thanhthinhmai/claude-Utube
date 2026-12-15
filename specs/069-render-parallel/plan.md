# Implementation Plan: Parallel Remotion render and fast self-check (069)

> Updated after research R1/R2: workers (separate browsers), not tabs. Items 1–3 below read with "workers" for "tabs"; render.mjs is unchanged.

**Branch**: `069-render-parallel` · **Spec**: [spec.md](spec.md) · **Level**: Light

## Technical Context
Python 3 (`tools/remotion/`, `tools/filmcheck/`), Node (`tools/remotion/render.mjs`, Remotion 4.0.530 `renderMedia({concurrency})`). Tests: `tests/remotion/` (unittest, no GPU: fake node/engine as the existing tests do).

## Constitution Check
- VI (no `lib/` edits): none. VII (engines): Remotion only. GPU rule: unchanged, software still stops with exit 3.
- Tests without network or GPU: yes (count `sigs` calls; check the request JSON carries `tabs`).

## Design
1. **Tabs setting** (`tools/filmcheck/editor.py`): `render_tabs()` → `STUDIO_RM_TABS` env, else `.studio/config.json → render_tabs`, else `DEFAULT_TABS`; clamp 1..8. `set_render_tabs(n)`. CLI `config render-tabs [<n>]` (no value prints it) in `tools/filmcheck/cli.py`.
2. **Engine** (`tools/remotion/engine.py` `run`): put `"tabs": editor.render_tabs()` in the request. `render.mjs`: video jobs use `concurrency: req.tabs || 1`; stills and audio unchanged.
3. **Log** (`tools/remotion/fixer.py`): the `render: … parts …, renderer …` line and the `fix` line add `tabs N`.
4. **Self-check** (`tools/remotion/selfcheck.py`): `_entry(doc, d, s, now=None)` takes precomputed sigs; `pass_all` and `set_point` compute `sigs` once. CLI `--pass` with a list/chapter goes through `pass_all` (already) — verify `--set` many in one call doesn't loop either.
5. **Measure** (after the ifn-full draft finishes, GPU free): render ifn-full frames of 3 parts with tabs 1, 2, 3, 4 into scratch (`fix`-style job via a small script calling `engine.run`), compare frames (ffmpeg PSNR vs tabs 1), blackdetect + freezedetect, time. Pick `DEFAULT_TABS` = fastest clean value (cap 4); write numbers to `research.md`.
6. **Docs**: `tools/remotion/CLAUDE.md` (render line), `docs/guide` Remotion article if it lists render settings, skill film-make one line.

## Files
`tools/filmcheck/editor.py`, `tools/filmcheck/cli.py`, `tools/remotion/engine.py`, `tools/remotion/render.mjs`, `tools/remotion/fixer.py`, `tools/remotion/selfcheck.py`, `tests/remotion/test_tabs.py` (new), `tests/remotion/test_selfcheck*.py` (extend), docs.
