# Implementation Plan: Quy trình phim Remotion đầy đủ trên app

**Branch**: `076-remotion-workflow` | **Date**: 2026-12-18 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/076-remotion-workflow/spec.md`

## Summary

A Remotion film with `film.json → "workflow": "full"` walks 9 steps on the app, each one a gated review point:
Script → Voice → Design → Animatic → Camera → Actions → Board (per part) → Video (per part) → Sound/Master/Publish.

The work comes in 2 waves (Clarifications 2026-12-18).

**Wave 1** (this plan in full) has five parts:

- **Step gates.** A step list for workflow films.
- **Design.** Built inside the same film: `episode/design.tsx` declares the design sheets. The kit adds a `<Id>Design` composition, and the stills are drawn on the GPU like Board stills. There are three groups (cast, sets, props), each approved separately. Approvals use the picture-compare carry of 075 FR-011, which is lifted into a shared module.
- **Video per part.** `remotion part <film> <part>` renders only the frames of that part into `out/parts/<part>.mp4`, with sound and the previous version kept. Each part is approved with `video@<part>`.
- **Master from parts.** The approved part videos are joined frame-exact into the raw video, then the existing mix and master path runs. The picture is not rendered again.
- **Moving a chat job to the app.** `job adopt` turns a chat job into an app job, so the app's worker handles "Send notes to Claude". coin-flip moves over this way, taking the approved Characters/Sets from coin-flip-sheet with it.

**Wave 2** is designed here so wave 1 does not block it. It covers Animatic (from the existing `<Id>Board` composition), Camera (camboard per scene, or a 2D table), Actions (`episode.json → actions`), and New film → Remotion.

## Technical Context

**Language/Version**: Python 3.11 (tools/filmcheck, tools/remotion, tools/studio, tools/runner); TypeScript/React (tools/remotion/kit, root); vanilla JS (tools/studio/studio/web/app.js)

**Primary Dependencies**: Remotion 4.0.530 (pinned), ffmpeg, FastAPI (studio server), existing `pins.Book` notes, `points.py` approvals, `boardparts.py` parts, `fixer.py`/`engine.run` renders, `appsync.py` pull/push

**Storage**: JSON files in the film folder: `checks.json → reviews`, `design/`, `board/`, `out/parts/`; app job docs in the studio store

**Testing**: unittest suites `sh tests/remotion/run.sh`, `tests/filmcheck`, `tests/ui` (+ JS), `tests/run.sh`, `tests/online`; Playwright check of the app page on a throwaway studio (ports 18850–18859)

**Target Platform**: WSL2 Linux with the GPU (WSLg headful Chrome), the desktop app on Host

**Project Type**: CLI + local web app (studio) + worker

**Performance Goals**:
- Design stills: under 2 min for 40 sheets.
- Part video for a 60 s part: about the cost of `remotion fix` for the same frames (≈ 10 min fixed + frames).
- Master from 15 parts: under 30 min (SC-008).

**Constraints**:
- GPU only (exit 3 on software).
- No Sonniss audio into any model.
- ElevenLabs only with consent.
- Films without `"workflow"` behave exactly as before (FR-007).
- Hashes of old films do not change.

**Scale/Scope**: coin-flip, which has 315 shots, 15 parts, ~9 cast, ~30 sets and ~10 props

## Constitution Check

| Principle | How the plan meets it |
|---|---|
| I. Spec là nguồn sự thật | Every task maps to an FR of spec 076 |
| II. Không đoán | 4 clarifications recorded; open points are in research.md with a chosen default |
| III. MVP trước | Wave 1 = US1 + US2 + FR-028/030, deliverable alone; wave 2 = US3–US6 |
| IV. Đo được | Part video frame counts are checked; approvals carry only on picture compare (max diff ≤ 12, mean ≤ 1.0); SC timings measured on coin-flip |
| V. Đơn giản | Reuses points, Board, parts, pins, fixer, appsync; one new composition (`<Id>Design`), one new folder per film (`design/`) |
| VI. lib/ untouched | No change in lib/ |
| VII. Engines | Remotion only, pictures drawn by studio code on the GPU, no AI images |
| VIII | Not concerned (no style learning) |
| IX. No spec per film | coin-flip is a pilot, not a spec |
| Bản quyền | Temp music in Animatic (wave 2) comes from the film's or the library's own beds; no new paid audio |

Gate: PASS. Re-checked after Phase 1: PASS (no new engine, no new dependency).

## Project Structure

### Documentation (this feature)

```text
specs/076-remotion-workflow/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md          # new and changed commands
│   ├── api.md          # app endpoints
│   └── design-tsx.md   # how a film declares its design sheets
└── tasks.md            # /speckit-tasks
```

### Source Code (repository root)

```text
tools/filmcheck/
├── points.py        # + "design", "video" points; workflow order/gates (WF_ORDER); "shots" off for workflow films
├── workflow.py      # NEW: is_workflow, steps(d) → 9 steps with state, next step, wave-2 "soon"
├── picapprove.py    # NEW: picture-keyed approvals lifted from boardparts (_snapshot/_carry/same_picture)
├── boardparts.py    # uses picapprove; default parts proposal (FR-022) moved here as propose()
├── design.py        # NEW: sheets, groups, build stills, notes (pins.Book "design/notes.json"), approve per group
├── designcli.py     # NEW: design suggest|build|status|note|approve
├── partvideo.py     # NEW: part videos, prev copy, notes by second, approve video@<part>, stale check
└── cli.py           # registers the new commands
tools/remotion/
├── kit/design.tsx   # NEW: CastLineup, CastTurn, ExprRow, SetPlate, PropSheet (hand at scale), withDesign()
├── root/Root.tsx    # + <Id>Design composition when the episode has design sheets
├── fixer.py         # + render_part(doc, part) → out/parts/<p>.mp4; master_from_parts(doc)
├── uses.py          # reused by `design suggest` (who/what each shot uses)
└── cli.py           # + remotion part|master --from-parts|workflow on
tools/studio/studio/
├── filmsteps.py     # + workflow_block, design_block, video_block
├── server.py        # + design/video note + approve endpoints, job adopt
├── reviews.py       # + "design", "video" in POINT_KINDS (approve per group / per part)
├── web/app.js       # step bar, Design panel (3 playlists), Video-per-part panel
└── web/style.css
tools/runner/worker.py   # resume prompts for design/video notes; adopted jobs without a session start a new one
tools/studio/studio_cli.py  # job adopt
tests/remotion/test_design.py, test_partvideo.py, test_workflow.py
tests/filmcheck/test_picapprove.py
tests/ui/test_workflow_api.py, tests/ui/js/*
```

**Structure Decision**: Extend the existing modules. New modules are added only where one concept had no home yet: workflow, design, part video, and picture approvals.

## Phases of delivery

1. **Foundation.** Add `workflow.py`, the new points and the gate order, and lift picture approvals into `picapprove.py` (075 tests must stay green).
2. **US1 Design.** Add the kit sheets, the `<Id>Design` composition, `design suggest|build|note|approve`, the app panel, and worker prompts.
3. **US2 Board and Video per part.** Add the default parts proposal, `remotion part`, the part video panel with the previous version and notes by second, `video@<part>` gates, and the master from parts.
4. **FR-030 and FR-028.** Add `job adopt`. Move coin-flip with `remotion workflow on --from coin-flip-sheet`, which carries approvals by picture.
5. **Polish.** Update docs (film-make, tools/remotion/CLAUDE.md, the docs/guide Remotion article), run all suites, and do a real coin-flip run with Design and part C01.
6. **Wave 2 (separate PR):** US3 Animatic, US4 Camera, US5 Actions, US6 New film → Remotion. See research R9–R12.

## Complexity Tracking

None. No principle is violated.
