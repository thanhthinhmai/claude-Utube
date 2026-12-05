# Tasks: Delete several films or styles at once

**Input**: [spec.md](spec.md), [plan.md](plan.md), [contracts/ui.md](contracts/ui.md)

## Phase 1: User Story 1 - Select and delete films or styles (P1)

- [x] T001 [US1] Write `tests/online/browser_bulk_delete.cjs`: sign in, Films page → hover shows a box, tick one, then 2 more cards, `#sel-del`, dismiss confirm once (nothing deleted), accept once, read `#sel-msg` and remaining cards; same on My styles with Select all + cancel bar
- [x] T002 [US1] Write `tests/online/test_bulk_delete.py`: account with 3 films (one linked to a running job) and 2 styles; run the browser script; assert 2 film dirs gone, in-use film kept and named in message, styles kept after confirm cancel then deleted after accept and their catalog lines removed; no page errors; skips when no browser (exit 77)
- [x] T003 [US1] Add `selectMode(opts)` helper in `tools/studio/studio/web/app.js`: Select button, card toggling, bar with count/Select all/Delete/Cancel, confirm listing names, sequential DELETE (204/404 = deleted, else kept with message), reload page then show `#sel-msg`
- [x] T004 [US1] Wire `pageFilms` (finished films grid only, online mode only) and `pageStyles` (online mode only) to `selectMode` in `tools/studio/studio/web/app.js`; card clicks and inner links/buttons must not navigate while selecting
- [x] T005 [P] [US1] Styles for tick overlay, `.picked` card, sticky `#sel-bar` in `tools/studio/studio/web/style.css` (works at 360 px wide)
- [x] T006 [US1] Run `sh tests/online/run.sh -p "test_bulk_delete.py" -v` until it passes

## Phase 2: Polish

- [x] T007 Run the 5 suites: `sh tests/run.sh`, `sh tests/learn/run.sh`, `sh tests/ui/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/online/run.sh`
- [x] T008 Check success criteria SC-001…SC-004 against the test and a by-hand run (quickstart)
