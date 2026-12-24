# Implementation Plan: fframes as the default renderer for new Remotion films

**Branch**: `083-fframes-default` | **Date**: 2026-12-24 | **Spec**: [spec.md](spec.md)

## Summary
New Remotion films record `"renderer": "fframes"` when this machine passes the fast path check (spec 082), otherwise
`"remotion"` with one line of reason. The fast path encodes with NVENC (owner Q1 → A) so the Windows installer can
ship `studio-ff.exe` with an LGPL FFmpeg, built in the release pipeline. The app shows and switches the renderer
(New film form, film page) and the job page shows the path and GPU. Constitution 4.3.0.

## Technical Context
- **Language**: Python 3.12 (tools), Rust (studio-ff, fframes =1.5.0), JavaScript (app page, Electron main), YAML (CI).
- **Dependencies**: BtbN FFmpeg n9.0 LGPL shared (pinned in `tools/fframes/bundle.lock`), electron-builder.
- **Storage**: `film.json → renderer`; `out/build.json → encoder`; `.studio/fframes-check.json` (10 min cache);
  Windows `%LOCALAPPDATA%\claude-utube\ff\bundle.json` + `bundle\<version>\`.
- **Testing**: `sh tests/remotion/run.sh` (ff tests with `fffake.py`), `sh tests/ui/run.sh` (app page, API),
  `cd desktop && npm test` (bundle copy logic), `sh tests/online/run.sh` (guide, apidocs), `sh tests/run.sh`.
- **Platform**: Windows + WSL2 with an NVIDIA GPU for the fast path; everything else Remotion.
- **Performance**: film creation ≤ 5 s extra (cached check); fast path speed as 082 (NVENC should not slow it).
- **Constraints**: GPU only; no GPL part in the installer; existing films unchanged byte for byte.

## Constitution Check (4.2.0)
- I Spec first: this spec and plan, owner approves before code. ✓
- II No guessing: the encoder was asked (Q1). ✓
- III MVP: US1 (default) works with the owner's hand build before US2 (installer). ✓
- IV Measured: SSIM bars and speed re-measured with NVENC (R1). ✓
- V Simple: one setting per film, one check reused; versioned bundle folder instead of locks. ✓
- VI `lib/` untouched; fframes pinned, not modified. ✓
- VII Needs amendment 4.3.0 (R7): the default changes and the app ships the program. Owner approval with this plan.
- IX Spec-kit for software. ✓

## Project Structure (files touched)
```
tools/fframes/src/main.rs          encoder field, NVENC params
tools/fframes/ff.py                program order (config bin → bundle.json → win_dir\bin), status "program", default()
tools/fframes/bundle.lock          FFmpeg LGPL url + sha256 (new)
tools/fframes/ci-build.sh          the CI build of studio-ff + ff-manifest.json (new)
tools/remotion/film.py             default_renderer()
tools/remotion/cli.py              remotion new --renderer; template new path
tools/remotion/ffpath.py           job encoder; record encoder
tools/remotion/fixer.py            reuse_plan: encoder differs → full redraw
tools/filmcheck/edit.py            op renderer-set
tools/studio/studio/api_online.py  me.fframes, body.renderer → job input
tools/studio/studio/filmsteps.py   render block: path, gpu, draw time, renderer
tools/studio/studio/web/app.js     New film radio, film page switch, job page line
tools/runner/agent.py              remotion new … --renderer
desktop/core.js (+ ffbundle.js)    copy resources/ff → bundle\<v>, bundle.json, prune when unlocked
desktop/electron-builder.yml       win.extraResources ff
.github/workflows/desktop-release.yml, desktop.yml   job fframes-win
desktop/core-build/credits-check.py  check ff-manifest licences against CREDITS
.specify/memory/constitution.md, CREDITS, docs/guide/06-video-remotion.md, CLAUDE.md files
tests/remotion/test_ffdefault.py, tests/ui/test_renderer.py, desktop/test/ffbundle.test.js (new)
```

## Phases
- Phase 0: [research.md](research.md) R1–R7 (done).
- Phase 1: [data-model.md](data-model.md), [contracts/cli.md](contracts/cli.md), [quickstart.md](quickstart.md).
- Order: NVENC live probe first (R1 risk) → US1 default → US2 bundle/CI → US3 app → polish.

## Complexity Tracking
- CI job on Windows (cost ×2 minutes) — needed to keep build tools off owners' machines (FR-005); cached by source.
