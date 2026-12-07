# Contracts: Desktop updates from GitHub Releases through the Host

## 1. GitHub (called by the Host app only)
- `GET https://api.github.com/repos/{updateRepo}/releases/latest` — headers `Authorization: Bearer <token>`, `Accept: application/vnd.github+json`, `X-GitHub-Api-Version: 2022-11-28`, `User-Agent: claude-Utube-desktop`. Uses `tag_name` and `assets[] {name, size, url}`.
- `GET {asset.url}` with `Accept: application/octet-stream` and the token → 302 to storage; the redirect is followed without the token.
- Answers mapped to the owner: 200 ok; 401 "token wrong or expired"; 404 "no release yet, or the token cannot read {repo}"; 403/429 rate limit "try later"; network error "GitHub cannot be reached".

## 2. Share gateway of the Host (specs/018), for paired Clients
All requests need a valid `X-CU-Client` (checked before these routes, unchanged).
- `GET /__cu/update` → 200 `release.json` of the releases folder (`{version, tag, files}`), or 404 `{"code":"no_updates"}` when the folder holds no valid release.
- `GET /__cu/update/{name}` → 200 the file when `{name}` is `release.json`, `release.json.sig` (if present) or a file listed in `release.json` and present and verified; 404 otherwise. `Content-Length` set; no directory parts accepted.
- Unpaired → 401/403 as today. The old pass-through to `{licenseServer}/api/license/releases` is removed.

## 3. Studio core
No change (the download page was dropped on 2026-12-07).

## 4. Desktop app (main process ↔ windows, tray)
- Tray (Host): `Restart to update (v)` (Windows, when ready) · `Updates…` (opens `updates.html`) · `Check for updates`. Tray (Client): `Restart to update (v)` · `Check for updates`.
- `updates.html` (Host): shows version running, newest in folder, source (GitHub / folder), last check and last error; buttons `Check now`, `Open releases folder`; token field `Save` / `Remove` (shows only "set, ends in …1234").
- `setup.html` (Host mode): optional field "GitHub update token" with a link to the guide.
- IPC: `updates:state` → `{running, folder: {version|null}, source, tokenSet, tokenLast4, lastCheck, lastError, pending}`; `updates:setToken(token)` → `{ok, error?}`; `updates:removeToken()`; `updates:check()` → state; `updates:openFolder()`.

## 5. Release workflow
- Unchanged files on the release: `.exe`, `.dmg`, `release.json`, `SHA256SUMS`, core manifests.
- Added: `desktop/build-config.json → updateRepo` set from `${{ github.repository }}` in the installers job (alongside the existing `licenseServer`).
