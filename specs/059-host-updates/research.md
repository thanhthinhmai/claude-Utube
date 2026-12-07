# Research: Desktop updates from GitHub Releases through the Host

## R1. Keep the app's own updater; change only where versions come from

- **Decision**: keep `desktop/updates.js` and the quit-time install of specs/017 (download to `.part`, check size and SHA-256 against `release.json`, rename; Windows runs the per-user NSIS installer `/S --updated --force-run` on quit or "Restart to update"; macOS opens the `.dmg`). Replace only the *source*: the Host reads its releases folder; a Client reads the Host's releases folder through the share gateway. No electron-updater.
- **Rationale**: the behaviour the user asked for (background download, silent install on quit, "Restart to update", macOS told and opened, Clients through the Host) already exists and is tested (`desktop/test/*.test.js`, smoke `update ready ok`, `installer started`). It is switched off only because its source is a license server that was never deployed (`scheduleUpdates`: `if (!LIC) return`). Constitution V (simple): one updater, not two. electron-updater would need `latest.yml`, a blockmap, a new dependency (and a `CREDITS` entry), a loopback feed server and a change to the release workflow, for the same result.
- **Alternatives**: electron-updater with a generic feed, as neb-creative-tool does (neb started without an updater of its own; we have one). Rejected for the reasons above. The user named electron-updater as neb's tool; the visible behaviour is the same, and the report to the user says so.

## R2. Fetching a release from the private repository

- **Decision**: `GET https://api.github.com/repos/<repo>/releases/latest` with `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, a generic `User-Agent` (`claude-Utube-desktop`). Download each needed asset from its API `url` with `Accept: application/octet-stream`; GitHub answers 302 to a signed storage URL. Node's `fetch` drops the `Authorization` header on a cross-origin redirect, so the token never reaches the storage host.
- **Files mirrored**: `release.json` first; then the installers it lists for Windows (`claude-Utube-Setup-<v>.exe`) and macOS (`claude-Utube-<v>-arm64.dmg`), each checked against `release.json`'s size and SHA-256 (`downloadTo`). `release.json.sig` too when the release has one. Core manifests are not needed by the apps and are skipped.
- **Repository**: `build-config.json → updateRepo`, written by the release workflow from `${{ github.repository }}`; default `thanhthinhmai/claude-Utube` in code so a build without it still works.
- **Errors in plain words**: 401 → "GitHub refused the update token (wrong or expired)"; 404 → "No release yet, or the token cannot read <repo>"; 403 with rate-limit headers → "GitHub asks to wait; trying again later"; network → "GitHub cannot be reached".
- **Alternatives**: the public `releases.atom` (repo is private, so no); `gh` CLI (not on users' computers).

## R3. Trust without the license signature

- **Decision**: with no license in the build, `release.json` is trusted because it came from GitHub over HTTPS with the owner's token (or the owner copied it by hand), and every installer must match its size and SHA-256. When the build has the license (specs/017) and the release carries `release.json.sig`, the signature is still checked; a licensed build refuses an unsigned release (unchanged rule). A Client trusts its Host through the pinned certificate and the pairing secret of specs/018.
- **Rationale**: the same trust neb-creative-tool uses; signing would bring back the secret the studio does not have.

## R4. Token storage

- **Decision**: Electron `safeStorage.encryptString` (DPAPI on Windows, Keychain on macOS) into `<userData>/update-token.bin`, file mode 600. The token is read only in the main process when calling GitHub; it is never written to logs, the config JSON, the core's arguments or environment, the share gateway, or a renderer (the window sees only "set / not set" and the last 4 characters). If `safeStorage.isEncryptionAvailable()` is false the app refuses to keep a token and says so (folder route still works).
- **Alternatives**: plain file (no), OS credential manager libraries (a native dependency for what safeStorage already does).

## R5. Clients through the Host

- **Decision**: `share.js` answers `/__cu/update` (the release, as `release.json` holds it) and `/__cu/update/<name>` (a file of the folder) from the Host's releases folder, for paired Clients only (the existing `X-CU-Client` check runs first). File names must match the release's file list; no path parts. The Client's existing code path stays: list → `release.json` → (`.sig` only when licensed) → installer via `downloadTo`.
- **Rationale**: replaces the license-server pass-through of specs/018 R5 with a local read; nothing else in the pairing changes.

## R6. The download page (dropped 2026-12-07)

- **Status**: the owner removed US4; nothing of this is built.
- **Former decision**: the desktop app starts the core with `app start --releases <folder>` (WSL path on Windows, like `--gate` and `--bridge`); the core keeps it in `STUDIO_DESKTOP_RELEASES`. New routes `GET /api/v1/desktop/releases` (signed-in: newest installer per system, version, size) and `GET /api/v1/desktop/releases/{name}` (file stream, names from `release.json` only). A page "Get the app" (`#/desktop`) in `app.js`, linked from the account menu. No folder given (development, the web service) → the page says no installer is held here.
- **Rationale**: the people who need installers already sign in to the studio; the core already serves files with auth checks.

## R7. Check timing and folder hygiene

- **Decision**: reuse `FIRST_CHECK_MS` (30 s) and `EVERY_MS` (4 h); "Check for updates" checks at once. The mirror writes into the releases folder only after a file is verified; after a newer version is complete the older installers, `.part` files and the older `release.json` are removed. A hand-copied folder is read the same way: `release.json` must be present; files it does not list are ignored.
- **Pending update on the Host**: points at the installer inside the releases folder (no second copy). A Client keeps downloading into its own `updates/` folder as today.
