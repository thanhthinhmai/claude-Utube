# Implementation Plan: API docs an agent can work from

**Branch**: `056-api-docs` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

FastAPI already builds the OpenAPI document from the routes (parameters, request and answer models). We lay written docs over it, the way neb-creative-tool keeps `lib/openapi/parts/*.json` beside its routes: one JSON file per group under `tools/studio/studio/apidocs/`, plus `intro.md` for the opening sections. A small module joins them onto the generated document on each build. A test keeps the files and the routes in step.

## Technical Context

**Language/Version**: Python 3.12 (FastAPI 0.x, as pinned), vanilla JS for the app link
**Primary Dependencies**: FastAPI's `get_openapi` and `get_swagger_ui_html` (already used)
**Storage**: files only (`apidocs/*.json`, `apidocs/intro.md`)
**Testing**: `tests/online/test_apidocs.py` (unittest, offline), plus the five suites
**Constraints**: no change to any route's behaviour (FR-009); the served reference still leaves out token-forbidden paths (specs/009 R7)

## Constitution Check

- I (spec first): spec 056 written, no technology in it. ✔
- II (no guessing): groups and the paid list come from the code (`POST /jobs` is the only `can_spend` check). ✔
- IV (measurable): SC-001..004 checked by the new test. ✔
- V (simple): data files plus one ~120-line module, no new library. ✔
- VI, VII, VIII, IX: not touched. ✔

## Design

### Files

```
tools/studio/studio/apidocs.py          builder: load parts, apply onto the generated spec, docs page HTML
tools/studio/studio/apidocs/intro.md    Conventions · Errors · Authentication · For agents
tools/studio/studio/apidocs/NN-<group>.json   one per group; NN gives the menu order
tools/studio/studio/server.py           hook the builder into both modes; own /api/v1/docs page
tools/studio/studio/web/app.js          "API docs" in the top menu
tools/studio/studio/mcp_server.py       list_operations also returns the group
tests/online/test_apidocs.py            coverage, groups, intro topics, paid marks, page options
```

### Part file format

```json
{
  "tag": {"name": "Jobs", "description": "One line."},
  "operations": {
    "GET /api/v1/jobs": {
      "summary": "List jobs",
      "description": "What it does and answers (Markdown).",
      "access": "member | owner | public | link | bridge",
      "claude": true,
      "paid": true
    }
  }
}
```

- `access` → a "Who can call it" line and the operation's `security` (`member`/`owner`: token or session; `public`, `link`, `bridge`: none).
- `claude: true` → a line "Starts Claude work (no credit used)".
- `paid: true` → `[Paid]` prefix, `x-paid`, the paid note, an `Idempotency-Key` header parameter and the 403/409 answers.

### Builder (`apidocs.apply(spec)`)

1. Read `intro.md` into `info.description`; add `components.securitySchemes`: `token` (HTTP bearer) and `session` (cookie, the accounts cookie name); add the shared `Error` schema `{error: {code, message}}`.
2. For each part in file-name order: register its tag; for each operation present in `spec.paths`, apply the fields above. Operations of the part absent from the spec are skipped (the test catches them).
3. `tags` = groups in file order. A part that fails to parse is skipped, so the page still opens.

### Docs page

`docs_url=None` on the app, and our own `GET /api/v1/docs` (not in the schema) from `get_swagger_ui_html` with `persistAuthorization`, `deepLinking`, `filter`, `docExpansion: "none"`, `displayRequestDuration`. Same address as today, so the "For agents" box and MCP links stay right.

### Test (`test_apidocs.py`)

- Build the app in online and local mode; the set of `METHOD path` in each served spec ⊆ documented set, and documented set ⊆ union of both modes' full route lists (stale entries fail with their name).
- Every operation: one tag from the parts, summary, description ≥ 40 characters.
- `info.description` mentions the 10 topics of US1 scenario 2.
- `POST /api/v1/jobs` is `x-paid` and has the `Idempotency-Key` parameter; every part entry with `paid` is marked.
- `/api/v1/docs` answers 200 with `persistAuthorization` and `filter` in the page.
- The app's top menu has the "API docs" link (string check on `app.js`).

## Complexity Tracking

None.
