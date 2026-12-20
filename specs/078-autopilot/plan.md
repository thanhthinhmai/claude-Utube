# Plan 078

- `tools/filmcheck/reviewerset.py`: settings `autopilot` (bool) next to `on`/`steps`; book `autopilot{kind: n}` (reset when
  the step is approved), `MAX_AUTOPILOT = 3`; CLI `reviewer autopilot on|off <film>`.
- `tools/runner/autopilot.py`: `decide(review, d)` → ("approve"|"revise"|"owner", note); `note_for(verdict)`.
- `tools/runner/worker.py`: `run_autopilot()` in tick after `run_reviews`: open reviews with reviewer state ask/error/
  stuck; resume message names the autopilot.
- `tools/studio/studio/reviews.py` + `tools/filmcheck/points.py`: source `autopilot`.
- `server.py` `ReviewerIn.autopilot`; `app.js` box + SOURCE label.
- Tests: `tests/ui/test_autopilot.py` (fake reviewer verdicts). Docs: CLAUDE.md line, tools/CLAUDE.md, guide 06.
