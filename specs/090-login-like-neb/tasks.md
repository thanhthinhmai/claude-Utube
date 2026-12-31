# Tasks: 090

- [x] T001 Accounts, limits, addresses (FR-001–005, 008); tests in `tests/online/test_accounts.py`, `test_users.py`
- [x] T002 Command (FR-009); test in `tests/online/test_accounts.py`
- [x] T003 Pages (FR-001, 002, 004, 006, 007); browser test `tests/online/browser_login.cjs`
- [x] T004 API docs, guide, CLAUDE.md
- [x] T005 Test suites
- [x] T006 Second comparison with neb: 5 per address, role change, sign-in page while signed in, sign-out, owner-only page (FR-002, 010–013)
- [ ] T007 Merge, then restart the app when no job is running

T005 (2026-12-29): run 87/87, ui, learn, filmcheck, online, license and the desktop tests. Four timing tests failed while everything ran side by side on a busy computer and passed when run alone. Not run: ae, remotion (nothing of theirs changed). The browser tests need `DISPLAY` and `WAYLAND_DISPLAY` unset here: with WSLg the test browser draws no frame, on main too.

T006: online and ui run again. `test_plan_run` `test_a_limited_account_hands_the_call_on` fails now and then: it wants a whole job done within 5 s and took 6 on the busy computer. `test_animatic_api` `test_in_browser` failed once under load and passed alone.
