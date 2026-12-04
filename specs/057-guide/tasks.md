# Tasks: Guide (057)

## Phase 1: Content (US1, US2)
- [x] T001 Seven articles in `docs/guide/` (Vietnamese; title, summary, relative links)

## Phase 2: Server (US1, US2)
- [x] T002 `tools/studio/studio/guide.py`: list, read, render, link rewrite, slug check
- [x] T003 `server.py`: `GET /api/v1/guide`, `GET /api/v1/guide/{slug}`
- [x] T004 `apidocs/19-guide.json`: the two operations

## Phase 3: App (US1)
- [x] T005 `index.html` menu item, `app.js` routes and page, `style.css` layout

## Phase 4: Tests (US3)
- [x] T006 `tests/online/test_guide.py`; update the group-order check of `test_apidocs.py`

## Phase 5: Verify
- [x] T007 `CLAUDE.md` pointer; five suites pass; open the page in a browser
