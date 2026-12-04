# Tasks: API docs an agent can work from (056)

## Phase 1: Builder (US1 foundation)
- [x] T001 `tools/studio/studio/apidocs.py`: load parts and intro, apply tags, summaries, descriptions, access, claude and paid marks, security schemes, Error schema
- [x] T002 `tools/studio/studio/apidocs/intro.md`: Conventions, Errors, Authentication, For agents
- [x] T003 `server.py`: apply in local mode (`app.openapi`) and in online `openapi_for_tokens`; own `/api/v1/docs` page

## Phase 2: Written docs (US1)
- [x] T004 Part files for Jobs, Reviews, Films, Film notes & sound, Cast
- [x] T005 Part files for Channels, Topics, Lessons, Styles & library, Measurements, Uploads & downloads
- [x] T006 Part files for Account, Auth, Owner settings, Users, Sound library, After Effects bridge, System

## Phase 3: Test (US3)
- [x] T007 `tests/online/test_apidocs.py`: coverage both ways, groups, description length, intro topics, paid marks, page options, app link

## Phase 4: App and MCP (US2)
- [x] T008 `web/app.js`: "API docs" in the top menu
- [x] T009 `mcp_server.py`: `list_operations` returns the group too

## Phase 5: Verify
- [x] T010 Five suites pass; open the page and check groups and filter
