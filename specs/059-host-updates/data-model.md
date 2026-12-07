# Data model: Desktop updates from GitHub Releases through the Host

## Update token (Host only)
- File `<userData>/update-token.bin`: the token encrypted with `safeStorage`; mode 600.
- Rules: trimmed; 20–255 printable characters; never logged or shown again (the window sees `{set: bool, last4}`); removing it deletes the file.

## Releases folder (Host only)
- `<userData>/releases/`:
  - `release.json` — as published by the release workflow: `{version, tag, files: [{name, size, sha256}]}`.
  - `release.json.sig` — only when the release has it (licensed builds).
  - `claude-Utube-Setup-<v>.exe`, `claude-Utube-<v>-arm64.dmg` — each matching its entry in `release.json`.
  - `*.part` — a download in progress; never served, removed on the next check.
- Valid when `release.json` parses, its version is `X.Y.Z[-pre]`, and every file name is plain (no `/` or `\`). An installer counts only when its size and SHA-256 match (checked once per file and remembered by size + mtime in `releases/.verified.json`).

## Update state (in the existing `config.json` of the app)
- `updates.lastCheck`: time (ms) of the last check; `updates.lastError`: short text or null; `updates.source`: `"github" | "folder" | "host" | "license"`.
- `pendingUpdate: {version, file}` (existing): on a Host, `file` is the installer inside the releases folder; on a Client, the file in `<userData>/updates/`.

## State of one check
`idle → checking → (up-to-date | downloading → ready | failed)`; `ready` shows "Restart to update (v)" on Windows, a message with Open on macOS. `failed` keeps the current version and records `lastError`.

## Build configuration
- `build-config.json → updateRepo` (`owner/name`), written by the release workflow; default `thanhthinhmai/claude-Utube`.
