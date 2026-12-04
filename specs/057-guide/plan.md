# Implementation Plan: Guide

**Branch**: `057-guide` (from `056-api-docs`: its new operations are written into the API docs) | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Seven Vietnamese Markdown articles in `docs/guide/NN-<slug>.md`. A small module reads them (title = first `# ` line, summary = first paragraph), renders one with the studio's safe Markdown (`resources.to_html`, raw HTML neutralised) and turns links `NN-slug.md` into app links `#/guide/NN-slug`. Two read-only API routes serve them; the app gets a "Guide" menu item and a two-column page (list + article).

## Technical Context

**Language**: Python 3.12 (FastAPI), vanilla JS (`app.js`), CSS
**Storage**: files in `docs/guide/` (shipped with the desktop core: it is built from `git archive` of the whole repo)
**Testing**: `tests/online/test_guide.py`; API docs test of 056 covers the two routes
**Constraints**: slug must match `^\d\d-[a-z0-9-]+$` and the file must exist in the folder (FR-006)

## Constitution Check

- I: spec 057 first, no technology in it. ✔ · II: language and placement decided by the user (2026-12-04). ✔
- IV: SC-001..004 checked by tests. ✔ · V: one ~50-line module, no new library. ✔ · VI–IX: not touched. ✔

## Design

```
docs/guide/01-bat-dau.md … 07-quy-trinh-thousand-days.md
tools/studio/studio/guide.py            articles(), article(slug), link rewrite
tools/studio/studio/server.py           GET /api/v1/guide, GET /api/v1/guide/{slug}
tools/studio/studio/apidocs/19-guide.json   group "Guide" (after System)
tools/studio/studio/web/index.html      "Guide" link in the side foot, above API docs
tools/studio/studio/web/app.js          routes #/guide and #/guide/<slug>, pageGuide()
tools/studio/studio/web/style.css       .guide layout (list beside article; stacked on narrow screens)
tests/online/test_guide.py              order, titles, summaries, links, commands, slug safety, UI wiring
CLAUDE.md                               one line pointing agents at docs/guide/
```

API answers:
- `GET /api/v1/guide` → `{"articles": [{"slug", "title", "summary"}]}`
- `GET /api/v1/guide/{slug}` → `{"slug", "title", "summary", "html"}`; 404 `not_found` for an unknown or bad slug.

Command check: every `sh bin/studio <word>` in the articles must be a top-level command of `bin/studio` (an arm of its main `case`).

## Complexity Tracking

None.
