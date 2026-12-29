# Plan: 090

Constitution: nothing in `lib/`, no new dependency, no change to the database's shape. Read first: neb `lib/auth/{session,server,access,password}.ts`, `proxy.ts`, `app/api/auth/*`, `app/login/*`, `components/settings/Users.tsx` (c6e85bd).

| Requirement | Where |
|---|---|
| FR-001 | `tools/studio/studio/accounts.py`, `api_online.py`, `mail.py`, `ratelimit.py`, `web/app.js`, `apidocs/13-auth.json` |
| FR-002 | `ratelimit.py` `check`, `note`, `clear`; `accounts.login`; the error carries `retry_after`; `app.js` `errText` |
| FR-003 | `accounts.current` renews at most every 10 minutes; `GET /me` renews the cookie |
| FR-004, 005 | `accounts.change`, `update_user`, `signout_all` take the session to keep |
| FR-006 | `app.js` `askPassword` (a `<dialog>`), `style.css` |
| FR-007 | `app.js` `loginHash`, `afterLogin`: only `#/…` of this page |
| FR-008 | `accounts._check_password` |
| FR-009 | `studio_cli.py` `app reset-password`, `accounts.reset_password` |

The `tokens` and `outbox` tables keep `reset` in their CHECK: old rows stay valid and no migration is needed. Mails of a kind that no longer exists are not sent.

Rollout: the app loads Python once, so it needs a restart after the merge. Links mailed before stop working then; the command replaces them.
