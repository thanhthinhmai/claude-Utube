# Tasks: 090

- [x] T001 Accounts, limits, addresses (FR-001–005, 008); tests in `tests/online/test_accounts.py`, `test_users.py`
- [x] T002 Command (FR-009); test in `tests/online/test_accounts.py`
- [x] T003 Pages (FR-001, 002, 004, 006, 007); browser test `tests/online/browser_login.cjs`
- [x] T004 API docs, guide, CLAUDE.md
- [x] T005 Test suites
- [ ] T006 Merge, then restart the app when no job is running

T005 (2026-12-29): run 87/87, ui, learn, filmcheck, online, license and the desktop tests. Four timing tests failed while everything ran side by side on a busy computer and passed when run alone. Not run: ae, remotion (nothing of theirs changed). The browser tests need `DISPLAY` and `WAYLAND_DISPLAY` unset here: with WSLg the test browser draws no frame, on main too.
