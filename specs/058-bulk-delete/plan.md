# Implementation Plan: Delete several films or styles at once

**Branch**: `058-bulk-delete` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)

## Summary

Add a selection mode to the Films and My styles pages of the app. The page deletes the chosen items one by one through the existing `DELETE /api/v1/films/{name}` and `DELETE /api/v1/styles/{slug}`, keeps going past failures, then reloads and reports. No server change.

## Technical Context

**Language/Version**: JavaScript (browser, no build step) in `tools/studio/studio/web/app.js`; CSS in `style.css`; tests in Python 3 unittest + Node/playwright-core
**Primary Dependencies**: none new
**Storage**: account folder of the app (`films/<name>/`, `my-styles/<slug>/`), deleted by the existing endpoints
**Testing**: `tests/online/test_bulk_delete.py` (API rules used by the page, plus a browser run via `browser_bulk_delete.cjs`); full suites `tests/run.sh`, `tests/learn/run.sh`, `tests/ui/run.sh`, `tests/filmcheck/run.sh`, `tests/online/run.sh`
**Target Platform**: the app (online mode: `bin/studio app start`, desktop app)
**Project Type**: web UI change
**Performance Goals**: deleting 20 items finishes within a few seconds (sequential requests on localhost)
**Constraints**: online mode only (FR-006), API and API docs unchanged
**Scale/Scope**: 2 pages, ~80 lines of JS, ~15 lines of CSS

## Constitution Check

- I Spec first: spec.md written, no tech in it beyond the scope note. ✓
- II No guessing: no open questions; no extra features (no undo, no bulk endpoint). ✓
- III MVP: one P1 story, testable on its own. ✓
- IV Verifiable: automated browser test covers select, confirm, partial failure, cancel; all 5 suites run before done. ✓
- V Simple: reuse existing endpoints and a single shared helper for both pages. ✓
- VI lib/ untouched. ✓  VII–IX not concerned.

## Project Structure

### Documentation (this feature)

```text
specs/058-bulk-delete/
├── spec.md
├── plan.md
├── research.md
├── quickstart.md
├── contracts/ui.md
└── tasks.md
```

### Source Code (repository root)

```text
tools/studio/studio/web/app.js     # selectMode() helper; pageFilms, pageStyles use it
tools/studio/studio/web/style.css  # tick box on card, sticky selection bar
tests/online/test_bulk_delete.py   # new
tests/online/browser_bulk_delete.cjs  # new
```

## Complexity Tracking

None.
