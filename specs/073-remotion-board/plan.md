# Implementation Plan: Board for Remotion films

**Branch**: `073-remotion-board` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)

## Summary

Remotion films get the same Board the After Effects films have (specs/045): one picture per shot on the app, a check
list Claude fills before sending, pins and "Send notes to Claude", and a gate on video. The picture of a Remotion shot is
a **flipbook**: 5 frames spread over the shot, drawn as stills on the GPU by the existing `remotion frames` path and
tiled in one strip. The Board code (`tools/filmcheck/board.py`, `boardcheck.py`, `boardcli.py`, the app's Board panel,
the review flow) is made engine-aware instead of copied. Freshness uses the per-shot signature the What If self-check
already computes (shot code + helper files it reaches + its frames + shared parts), so a change to a shared part (bed,
kitchen) marks every shot that reaches it. The check list for Remotion is the 11 What If points plus 4 physical-sense
points; the 11 points are written through to `selfcheck.json` so the existing render gate keeps one source of truth.

## Technical Context

**Language/Version**: Python 3.11 (studio tools), TypeScript/React (Remotion kit, unchanged), vanilla JS (app page)

**Primary Dependencies**: existing: Remotion 4.0.530 still drawing via `tools/remotion/engine` (GPU Chrome), Pillow
(tiling), `filmcheck.pins` (notes), `filmcheck.points` (review points)

**Storage**: files in the film folder: `board/S#.jpg`, `board/checks.json`, `board/notes.json`, `board/history.jsonl`
(same layout as the AE Board)

**Testing**: unittest suites: `tests/remotion/run.sh`, `tests/filmcheck/run.sh`, `tests/ui/run.sh`, `tests/run.sh`

**Target Platform**: WSL2 / Linux with WSLg GPU Chrome; the desktop app (Host)

**Project Type**: CLI + local web app

**Performance Goals**: 60-shot Board ≤ 5 min; 2 changed shots < 1 min (SC-001). Measured: 300 frames at 480 px ≈ 4 min.

**Constraints**: GPU only (software fallback → exit 3); no ElevenLabs; old Remotion films unchanged (SC-006); no edits in
`lib/`

**Scale/Scope**: films of 60–300 shots; a Board per film, built per chapter or per shot list

## Constitution Check

| Principle | Check |
|---|---|
| I Spec is the source | spec.md approved in chat ("Ok làm đi") |
| II No guessing | no open clarifications; defaults recorded in research.md |
| III MVP by story | US1 flipbooks → US2 check → US3 notes → US4 gate → US5 shared parts |
| IV Measurable | SC-001 timed, SC-002 on the pre-fix backup, SC-006 by hash compare |
| V Simple | reuse AE Board files/UI; one new module (`tools/remotion/flipbook.py`) |
| VI Library untouched | nothing in `lib/` |
| VII Engines | Remotion stays page-engine; Board dispatch by `film.json → engine`, no mixing |
| IX Spec-kit for software | this is studio software; no film-specific code in tools |

Pass. Re-checked after design: pass.

## Project Structure

### Documentation (this feature)

```text
specs/073-remotion-board/
├── plan.md  research.md  data-model.md  quickstart.md
├── contracts/cli.md
└── tasks.md
```

### Source Code (repository root)

```text
tools/remotion/flipbook.py        # NEW: frames job for a shot list → tiled strips board/S#.jpg (GPU, exit 3 on software)
tools/remotion/cli.py             # render/fix gate: Board approval when the point is on; `remotion new` turns it on
tools/filmcheck/board.py          # engine dispatch: film(), src_sha(), build(), items; Remotion write-through to selfcheck
tools/filmcheck/boardcheck.py     # items_for(engine): AE 11 · Remotion 11 What If + 4 physical
tools/filmcheck/boardcli.py       # --chapter, "reaches N shots" line, messages per engine
tools/filmcheck/points.py         # board point valid for Remotion films; default on for new Remotion films only
tools/studio/studio/filmsteps.py  # board_block not AE-only; chapter/scene/start/len/line per shot
tools/studio/studio/web/app.js    # Board panel: strip picture, chapter groups, label without "(After Effects films)"
tools/runner/worker.py, agent.py  # Board notes prompt and Board step for Remotion (flipbook, no video)
tests/remotion/test_board.py      # NEW
docs/guide/06-video-remotion.md, .claude/skills/film-make/SKILL.md, tools/remotion/CLAUDE.md
```

**Structure Decision**: extend the existing Board (one Board concept, two engines) rather than a parallel Remotion copy.

## Complexity Tracking

None.
