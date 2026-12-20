# Implementation Plan: Agent duyệt (reviewer)

**Branch**: `077-reviewer-agent` | **Date**: 2026-12-19 | **Spec**: [spec.md](spec.md)

## Summary
The app worker gains a reviewer pass: when a film job has an open review request and the reviewer is on for that
film and step, the worker runs one independent `claude -p` turn (Opus, like `filmcheck/editor.py`) with read-only
tools inside the job's film folder, the step's checklist and its status commands. The turn returns a verdict
(approve | notes | ask) that follows a JSON schema. The worker applies it through the paths that exist: `reviews.decide`
(source `reviewer`), the step's note ops in `edit.py` then a revise decision, or a question shown on the review.

## Technical Context
- Python 3.12 (worker, filmcheck, studio), the app's vanilla JS (app.js), Claude Code CLI `claude -p`.
- Reuse: `reviews.decide/point_decision` (all checks and gates), `edit.py` note ops per step, `editor.py` pattern
  (claude -p, --json-schema, proxy env in online mode, models.current()), worker `tick`.
- Storage: verdicts on the review doc (`reviewer` field) and in the film's `checks.json → reviews.reviewer[]` log;
  settings in `film.json → reviewer`.
- Tests: unittest with a fake reviewer runner (no Claude call), UI browser check of the verdict block.

## Constitution Check
- I Spec first: this spec. II No guessing: the two choices were asked (2026-12-19). IV Measured: verdicts carry
  per-item results; SC-001…005 are counted on coin-flip. V Simple: one module + checklists as files, no new service.
- VI lib/ untouched. Sonniss: the reviewer never receives audio, only numbers and frames (constraint in the prompt
  and no audio tool). Opus only (models.current()).
- Gate: PASS.

## Project Structure
- `tools/runner/reviewer.py`: build the prompt, run claude -p, validate the verdict (schema), `fake` runner for tests.
- `tools/runner/checklists/<kind>.md`: checklist per step (technical, UI/UX, craft) with how to see each item.
- `tools/runner/worker.py`: `run_reviews()` in `tick` (one reviewer at a time, background thread, timeout), apply.
- `tools/filmcheck/reviewerset.py`: settings in film.json, round counts, undo marks; CLI `reviewer on|off|status`.
- `tools/studio/studio/reviews.py`: source `reviewer`; owner wins; `undo_reviewer(rid)`; server route.
- `tools/studio/studio/web/app.js` + style.css: verdict block on the review/approve bar, "Approved by reviewer",
  "Undo reviewer approval", reviewer toggle on the job page and New film.
- Docs: CLAUDE.md, film-make skill, docs/guide/06, tools/CLAUDE.md.

## Phases
1. Core: settings, verdict schema, reviewer runner (fake + real), apply approve (US1).
2. Notes and rounds (US2), ask (US3).
3. Owner control and UI (US4).
4. Pilot on coin-flip (US5), docs, all suites.
