# Tasks: Board for Remotion films

**Input**: spec.md, plan.md, research.md, data-model.md, contracts/cli.md

## Phase 1: Setup

- [X] T001 Add `tests/remotion/test_board.py` skeleton with a fake Remotion film fixture (reuse `_fake_film` style from tests/remotion/test_acting.py) and register it in tests/remotion/run.sh

## Phase 2: Foundational

- [X] T002 Add `items_for(engine)` to tools/filmcheck/boardcheck.py: AE → ITEMS + traps (unchanged); Remotion → 11 What If points (`read, sizes, light, pop, depth, full, perspective, acting, continuity, text, ours`) + `contact, cause, task, place`; blocking = physical 4 + `perspective, full, continuity, acting, ours`
- [X] T003 Engine dispatch in tools/filmcheck/board.py: `engine_of_film(d)`, `film(d)` accepts Remotion (loads `tools/remotion/film.py` doc), `src_sha` = `selfcheck.sigs` for Remotion, `stale()` over timeline shots; every use of `boardcheck.ITEMS` goes through `items_for`
- [X] T004 tools/filmcheck/points.py: `board` valid for Remotion films; on when `film.json → "board": true` or turned on; `skip_reason` says "not an After Effects or Remotion film" otherwise

## Phase 3: US1 Flipbooks (P1)

- [X] T005 [US1] New tools/remotion/flipbook.py: `frames_for(doc, shots, n=5)` (shares 0.08/0.3/0.5/0.7/0.92, `episode.json → board.frames` 4–6), one `remotion frames` job for all shots (GPU; software → exit 3), tile each shot's frames into `board/S#.jpg` with frame numbers
- [X] T006 [US1] Remotion branch of `board.build` in tools/filmcheck/board.py calling flipbook; rows carry `frames`; `--chapter C01` in tools/filmcheck/boardcli.py selects the chapter's shots
- [X] T007 [US1] Tests: frames spread and count, only stale shots rebuilt, chapter selection, exit 3 on software (stub drawer) in tests/remotion/test_board.py

## Phase 4: US2 Claude check (P1)

- [X] T008 [US2] `board.record` for Remotion: item ids from items_for; the 11 What If points written through to selfcheck.json (same sig) in tools/filmcheck/board.py
- [X] T009 [US2] `board send` refuses unchecked or failing blocking items (physical 4 included) for Remotion; test in tests/remotion/test_board.py
- [X] T010 [US2] The 4 physical points with examples in boardcheck.RM_ITEMS and the film-make skill (refs/ stays a verbatim copy, tools/remotion/CLAUDE.md)

## Phase 5: US3 Owner notes (P1)

- [X] T011 [US3] tools/studio/studio/filmsteps.py `board_block`: Remotion films too; rows add `chapter`, `start`, `len`, `line`
- [X] T012 [US3] tools/studio/studio/web/app.js Board panel: strip picture, chapter headers, POINTS label "Board (before video)"; no AE-only wording
- [X] T013 [US3] tools/runner/worker.py Board-notes prompt and tools/runner/agent.py Board step: Remotion variant (edit episode/ code, `board build <film> <shots>`, `board check`, reply notes, never render)
- [ ] T014 [US3] Tests: board_block for a Remotion film (tests/ui), worker prompt variant (tests/run.sh suite)

## Phase 6: US4 Gate on video (P2)

- [X] T015 [US4] tools/remotion/cli.py `_gate`: when board point on, refuse render/fix unless approved and not stale; owner exemption = the existing point skip (no per-shot `qc except`); `remotion new` writes `"board": true` in film.json
- [ ] T016 [US4] Tests: refuse before approval and old film without board unchanged (done); pass after approval, stale after change (to add)

## Phase 7: US5 Shared parts (P2)

- [X] T017 [US5] `board build` prints which shots a change reaches (helper names not printed yet) in tools/filmcheck/boardcli.py
- [X] T018 [US5] Test: changing a helper used by 3 shots across 2 chapters marks exactly those 3 stale

## Phase 8: Polish

- [X] T019 Docs: docs/guide/06-video-remotion.md, .claude/skills/film-make/SKILL.md (What If step 5 → Board), tools/remotion/CLAUDE.md, CLAUDE.md line
- [ ] T020 Trial on coin-flip C01: time the build (SC-001), SC-002 on the pre-fix backup, SC-005 vs `remotion uses`
- [ ] T021 Run all suites: tests/run.sh, filmcheck, learn, ui, render, remotion

## Dependencies
T002–T004 before all stories; US1 → US2 → US3; US4 and US5 after US1. MVP = US1 + US2.
