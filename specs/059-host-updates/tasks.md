# Tasks: Desktop updates from GitHub Releases through the Host

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/updates.md](contracts/updates.md), [quickstart.md](quickstart.md)

**Tests**: included: the success criteria (SC-003, SC-004, SC-005) are checked by tests.

## Phase 1: Setup

- [X] T001 Add the fake GitHub server `desktop/test/fake-github.mjs`: `GET /repos/:owner/:repo/releases/latest` (401 without `Authorization: Bearer <token>` matching `FAKE_GITHUB_TOKEN`, 404 when no release, `{tag_name, assets:[{name,size,url}]}` otherwise) and `GET /assets/:name` that answers 302 to `/storage/:name` on a second port (a different origin) which answers 401 when it receives any `Authorization` header; files come from a folder given on the command line; prints its port.
- [X] T002 [P] Add a helper in `desktop/test/fake-github.mjs` (exported `makeRelease(dir, version, systems)`) that writes test installers and a matching `release.json` (`{version, tag, files:[{name,size,sha256}]}`) for tests and smoke.

## Phase 2: Foundational (blocks all stories)

- [X] T003 Create `desktop/releases.js` (`@ts-check`, no Electron): `readFolder(dir)` → `{version, release, files}` or null (valid when `release.json` parses, version matches `X.Y.Z[-pre]`, every name has no `/` or `\`; ignores `.part` and unlisted files); `verifiedFile(dir, entry)` → true when size and SHA-256 match, remembered by size + mtime in `releases/.verified.json`; `prune(dir, release)` removes older installers, `.part` files and files not in `release`.
- [X] T004 In `desktop/releases.js` add `mirrorGitHub({repo, token, dir, fetch, log})`: calls `releases/latest` with headers `Authorization: Bearer`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent: claude-Utube-desktop`; returns `{changed:false}` when the folder already holds that version; else downloads `release.json` (and `release.json.sig` if an asset) then each installer listed for Windows and macOS through `updates.downloadTo` (Accept `application/octet-stream`, redirect followed without the token), then `prune`; maps 401/404/403-429/network errors to the plain texts of contracts §1; never puts the token in a thrown message or `log` line.
- [X] T005 [P] In `desktop/updates.js` add `trustRelease(bytes, sig, publicKey|null)`: with a public key (licensed build) require a valid signature (existing `verifyRelease`); without one parse and shape-check only; export it; keep `pickAsset` per system.
- [X] T006 [P] Write `desktop/test/releases.test.js`: valid/invalid folder, unlisted and `.part` files ignored, damaged file (one changed byte) and short file never verified (SC-004), prune keeps only the newest, mirror from the fake GitHub (new version downloaded, same version no-op, 401 and 404 texts), the storage host never sees the token, the token string appears in no error or log line (SC-005).
- [X] T007 [P] Extend `desktop/test/updates.test.js` for `trustRelease` (signed required when a key is given, unsigned accepted without a key, bad shape refused).

**Checkpoint**: `node --test desktop/test/releases.test.js desktop/test/updates.test.js` passes.

## Phase 3: User Story 1 - The Host keeps itself up to date (P1) 🎯 MVP

**Goal**: with a token, the Host mirrors the newest release and installs it on quit / "Restart to update" (Windows) or opens the DMG (macOS).
**Independent test**: quickstart "By hand" steps 1–3; smoke `--smoke-update` with the fake GitHub.

- [X] T008 [US1] Token store in `desktop/main.js`: `<userData>/update-token.bin` written with `safeStorage.encryptString`, mode 600; `tokenState()` → `{set, last4}`; `setToken(t)` trims, accepts 20–255 printable characters, refuses when `safeStorage.isEncryptionAvailable()` is false; `removeToken()` deletes the file; the token is never written to `config.json`, logs, core arguments or a renderer.
- [X] T009 [US1] Releases folder in `desktop/main.js`: `RELEASES = <userData>/releases`; `updateRepo` from `build-config.json → updateRepo`, default `thanhthinhmai/claude-Utube`; `CU_GITHUB_API` (unpackaged or smoke only) overrides `https://api.github.com`.
- [X] T010 [US1] Rewrite `updateSource()`/`checkUpdates(manual)` in `desktop/main.js`: Host → if a token is set run `releases.mirrorGitHub` first (source `github`), then read the folder (source `folder`); a licensed Host with a lease and no token keeps the license source but saves what it fetches (`release.json`, `.sig`, installers) into `RELEASES` too, so Clients always read the same folder; offer only `upd.newer(version, app.getVersion())`; the pending update points at the verified installer inside `RELEASES` (no copy); record `updates.lastCheck`, `updates.lastError`, `updates.source` in `config.json`; background failures only logged, manual ones shown in a dialog in plain words; drop the `if (!LIC)` guards in `checkUpdates`, `scheduleUpdates` and the tray item.
- [X] T011 [US1] Tray in `desktop/main.js`: Host gets `Updates…` (opens `updates.html`) and `Check for updates` always; `Restart to update (v)` unchanged; the safe quit (`stopCore`) still runs before the installer starts.
- [X] T012 [P] [US1] Create `desktop/updates.html` (same look as `share.html`): version running, newest in folder, source, last check, last error; `Check now`, `Open releases folder`; token field with `Save` / `Remove`, showing only "set, ends in …last4"; link to the guide article; add `updates:*` channels to `desktop/preload.js` and the IPC handlers `updates:state|setToken|removeToken|check|openFolder` in `desktop/main.js` per contracts §4.
- [X] T013 [P] [US1] Optional "GitHub update token" field in Host mode of `desktop/setup.html`, saved through `updates:setToken` on finish (empty = skip).
- [X] T014 [US1] Smoke in `desktop/main.js` `smokeUpdate()`: when `CU_SMOKE_UPDATE_TOKEN` is set, save it with `setToken`, run `checkUpdates(true)`, print `smoke: update mirror ok` when the folder holds the fake release and `smoke: update ready ok`; then quit (Windows prints `installer started`); grep the log folder for the token and fail if found.
- [X] T015 [US1] Add an unlicensed update smoke to `.github/workflows/desktop.yml` (Windows and macOS): start `test/fake-github.mjs` with a release made by `makeRelease` at a higher version, run the app with `CU_GITHUB_API`, `CU_SMOKE_UPDATE_TOKEN`, `--smoke-update`, and check the three smoke lines; keep the existing licensed smoke.

**Checkpoint**: US1 works alone: a Host with a token updates itself.

## Phase 4: User Story 2 - Paired team computers update from the Host (P2)

**Goal**: Clients get versions from the Host's folder through the pinned gateway, no token.
**Independent test**: quickstart step 4; `share.test.js` and the Client smoke.

- [X] T016 [US2] In `desktop/share.js` replace the license pass-through of `/__cu/update`: `o.update()` now returns the releases folder; `GET /__cu/update` → `release.json` of a valid folder or 404 `{"code":"no_updates"}`; `GET /__cu/update/{name}` → only `release.json`, `release.json.sig` (if present) or a listed and verified installer, with `Content-Length`; anything else 404; the `X-CU-Client` check still runs first.
- [X] T017 [US2] In `desktop/main.js` give `share.start` the folder (`update: () => RELEASES`) and make the Client path of `checkUpdates` use `upd.trustRelease` (signature only when `LIC`), so an unlicensed Client takes the Host's release.
- [X] T018 [P] [US2] Extend `desktop/test/share.test.js`: a paired request gets `release.json` and a file from a test folder; an unpaired request is refused; `../` and unlisted names give 404; an empty folder gives `no_updates`.
- [X] T019 [US2] Update `desktop/test/fake-host.mjs` and the Client update smoke (`CU_SMOKE_UPDATE=1` in `smokeClient`) to serve a folder made by `makeRelease` with no license; adjust the Client smoke step in `.github/workflows/desktop.yml`.

## Phase 5: User Story 3 - The owner fills the releases folder by hand (P3)

**Goal**: no token: files copied into the folder are offered.
**Independent test**: quickstart step 5.

- [X] T020 [US3] In `desktop/updates.html` and the tray, with no token show "Updates come from GitHub when a token is set, or from files copied into the releases folder" and the `Open releases folder` button (creates the folder if missing); `checkUpdates` reads the folder with no token (covered by T010; add a case to `desktop/test/releases.test.js` for a folder filled by hand with `release.json` + one installer, and one without `release.json` that is ignored).

## Phase 6: User Story 4 - A download page for the team (P3)

Dropped by the owner on 2026-12-07 (T021–T025 were built, then removed from the code).

## Phase 7: Polish & cross-cutting

- [X] T026 Write `updateRepo` into `desktop/build-config.json` in `.github/workflows/desktop-release.yml` (installers job) from `${{ github.repository }}`, merged with the existing `licenseServer` when set.
- [X] T027 [P] Write the Vietnamese guide `docs/guide/NN-cap-nhat-app.md` (create the token: fine-grained, repository `claude-Utube`, Contents read-only; paste in tray › Updates…; update by hand through the releases folder; team computers; 0.3.3 needs one last hand install); `tests/online/test_guide.py` must pass.
- [X] T028 [P] Update `desktop/INSTALL.md`, `desktop/CLAUDE.md` (section "License và tự cập nhật" → updates through the Host, specs/059) and one line in the root `CLAUDE.md`.
- [X] T029 Run all suites: `node --test desktop/test/*.test.js`, `sh tests/run.sh`, `sh tests/ui/run.sh`, `sh tests/learn/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/online/run.sh`; fix failures.
- [X] T030 Check against the success criteria (SC-001…SC-007) and record the result in `specs/059-host-updates/quickstart.md` (what was tested automatically, what waits for the hand test with the real release 0.3.4).

## Dependencies

- Phase 1 → Phase 2 → US1 (Phase 3). US2 needs T003/T005 and the folder from T009; US3 needs T010; US4 dropped.
- Order: Setup → Foundational → US1 (MVP) → US2 → US3 → Polish.

## Parallel examples

- Phase 2: T005, T006, T007 together after T003–T004 are written.
- US1: T012 and T013 while T010–T011 are in progress.

## Implementation strategy

MVP is US1: a Host with a token updates itself. Then US2 (Clients), US3 (folder by hand, mostly covered by US1). Release `desktop-v0.3.4` after Polish and install it by hand once over 0.3.3; later versions arrive by themselves.
