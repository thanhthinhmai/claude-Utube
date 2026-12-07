# Implementation Plan: Desktop updates from GitHub Releases through the Host

**Branch**: `059-host-updates` | **Date**: 2026-12-07 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/059-host-updates/spec.md`

## Summary

Turn on the desktop app's self-update with no license server, as neb-creative-tool does. The Host keeps a releases folder, filled from the private repository's newest GitHub release with the owner's token (or by hand), and updates itself and its paired Clients from that folder. The app's own updater of specs/017 (verify size and SHA-256, silent NSIS install on quit, "Restart to update", macOS opens the DMG) is kept; only its source changes (research R1). (The download page of US4 was dropped by the owner on 2026-12-07.)

## Technical Context

**Language/Version**: JavaScript (Node 22, Electron, `@ts-check`) in `desktop/`; Python 3.12 (FastAPI) in `tools/studio/`; plain JS in `tools/studio/studio/web/app.js`

**Primary Dependencies**: existing only: Electron (`safeStorage`, `Tray`, `Notification`), Node `fetch`, FastAPI. No new package (no electron-updater, research R1)

**Storage**: files in the app's userData: `update-token.bin` (encrypted), `releases/`, `config.json` (existing)

**Testing**: `node --test desktop/test/*.test.js` (in `tests/ui/run.sh`), `tests/online` (unittest), desktop smoke with a fake GitHub server

**Target Platform**: Windows 10/11 (core in WSL2) and macOS arm64, Host and Client modes

**Project Type**: desktop app + local web service

**Performance Goals**: a release ready within 4 h 5 min in the background, within 2 min of "Check for updates" (SC-001)

**Constraints**: token only in the Host's main process (SC-005); no half or mismatched file ever offered (SC-004); updates must not stop a running job (safe quit of specs/015)

**Scale/Scope**: one Host, a handful of Clients; installers ~0.75–1.6 GB

## Constitution Check

| Principle | Check |
|---|---|
| I. Spec is the source of truth | spec.md written and validated; this plan follows it |
| II. No guessing | no open questions; neb-creative-tool's design and our specs/017–018 code read first |
| III. MVP first, by user story | US1 (Host self-update) alone is shippable; US2–US3 add on |
| IV. Measurable | SC-001…SC-007 have tests or a hand check in quickstart.md |
| V. Simple | one updater (the existing one), no new dependency; the license pass-through is replaced, not duplicated |
| VI. Library untouched | `lib/` not touched |
| VII–VIII (engines, style learning) | not concerned |
| IX. Spec-kit for software | yes (Full level) |
| System software | nothing installed on the OS; the app only installs its own new version, as since specs/017 |
| Secrets | the token stays encrypted on the Host, never in the repo, logs, chat or core |

Result: pass, no exception. Re-checked after design: pass.

## Project Structure

### Documentation (this feature)

```text
specs/059-host-updates/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/updates.md
└── tasks.md            # /speckit-tasks
```

### Source Code (repository root)

```text
desktop/
├── releases.js         # NEW, logic only: read/verify a releases folder, mirror from GitHub, prune; no Electron
├── updates.js          # trust rule: signature only when licensed; pickAsset per system (unchanged API)
├── main.js             # source choice (folder / host / license), token in safeStorage, tray Updates…, IPC
├── share.js            # /__cu/update served from the releases folder (paired Clients only)
├── updates.html        # NEW: the Updates window (Host)
├── setup.html          # optional token field (Host mode)
├── preload.js          # updates:* IPC
└── test/
    ├── releases.test.js    # NEW
    ├── fake-github.mjs     # NEW: releases/latest + asset redirects, checks the token
    └── share.test.js       # /__cu/update from a folder
.github/workflows/desktop-release.yml  # build-config.json gets updateRepo
docs/guide/NN-cap-nhat-app.md          # NEW Vietnamese guide; desktop/INSTALL.md, desktop/CLAUDE.md updated
```

**Structure Decision**: the existing desktop + core layout; new logic goes in one pure module (`desktop/releases.js`) so it is testable with `node --test` without Electron, like `license.js` and `share.js`.

## Phases (for tasks)

1. **Folder and mirror (US1, US3)**: `releases.js` (`readFolder`, `verifyFile`, `mirrorGitHub(repo, token, dir, fetch)`, `prune`), fake GitHub, tests including token-redaction and damaged/partial files.
2. **Host app (US1, US3)**: token store (`safeStorage`), `updateSource()` → folder; `checkUpdates` without `LIC`; schedule always on; tray `Updates…`; `updates.html`; setup field; smoke `--smoke-update`.
3. **Clients (US2)**: `share.js` serves the folder; Client path skips the signature when unlicensed; test with the fake Host.
4. ~~Download page (US4)~~: dropped by the owner (2026-12-07).
5. **Release and docs**: `updateRepo` in the workflow; guide article, INSTALL.md, desktop/CLAUDE.md, root CLAUDE.md line; a test release `desktop-v0.3.4` checked by hand (quickstart "By hand").

## Complexity Tracking

None.
