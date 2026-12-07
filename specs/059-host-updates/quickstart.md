# Quickstart: check Desktop updates from GitHub Releases through the Host

## Automated
```bash
node --test desktop/test/*.test.js     # mirror from a fake GitHub, folder rules, share /__cu/update, token never logged
sh tests/ui/run.sh                     # includes the desktop tests
sh tests/online/run.sh                 # guide article and links
```
Smoke without a real GitHub (fake GitHub server `desktop/test/fake-github.mjs` serving release N+1):
```bash
cd desktop
CU_CONFIG_DIR=$(mktemp -d) CU_CORE_CMD='["node","test/fake-core.mjs"]' CU_GITHUB_API=http://127.0.0.1:<port> \
  CU_SMOKE_UPDATE_TOKEN=test-token env -u ELECTRON_RUN_AS_NODE npx electron . --smoke-update
# expected lines: "smoke: update mirror ok", "smoke: update ready ok"; the token string appears in no log file
```

## By hand (real release, Windows)
1. Install version N built from this branch (or a `desktop-vX.Y.Z-test` tag) on the Host.
2. Tray › Updates… → paste a fine-grained token (repository `claude-Utube`, permission Contents: read-only) → Save → Check now.
3. Expected: "Newest in folder: N+1", tray shows "Restart to update (N+1)". Choose it: the app restarts on N+1; films, styles, accounts and pairing are unchanged.
4. On a paired Client on N: Check for updates → "Restart to update (N+1)" with no token on the Client.
5. Remove the token; copy `release.json` and an installer of a newer release into Updates › Open releases folder → Check now → offered as in step 3.

## Result (2026-12-07)

| Criterion | How checked | Result |
|---|---|---|
| SC-001 ready within 4 h 5 min / 2 min | first check 30 s after start, then every 4 h (`FIRST_CHECK_MS`, `EVERY_MS`); "Check now" mirrors at once (smoke) | by design; timing on a real release waits for 0.3.4 |
| SC-002 N → N+1 by quit or Restart to update, data kept | smoke `installer started` on quit (Host and Client); the installer is the same per-user NSIS of specs/017 | automated part passes; real install waits for 0.3.4 |
| SC-003 Client needs no token, never calls GitHub | Client smoke with and without license through the fake Host; Client code has no GitHub path | pass |
| SC-004 damaged or partial file never offered | `releases.test.js` (one byte, short file, tampered GitHub asset), `share.test.js` (damaged file not served) | pass |
| SC-005 token never leaks | tests: storage host never sees it, not in errors/logs; smoke `token kept ok` scans the config folder | pass |
| SC-006 setup under 5 minutes | guide `docs/guide/08-cap-nhat-app.md` | waits for the owner's first setup |
| SC-007 0.3.4+ reaches the owner by itself | — | waits for the release after 0.3.4 |

Suites: `node --test desktop/test/*.test.js` 55 pass; `tests/run.sh`, `tests/ui`, `tests/learn`, `tests/filmcheck`, `tests/online` (277, OK) pass. Local Electron smokes on WSL: Host from fake GitHub, licensed Client, unlicensed Client: all lines present.
