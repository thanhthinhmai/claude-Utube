# Data model: 083

## film.json → renderer
- `"fframes"` | `"remotion"`; absent = `"remotion"` (spec 082 rule, unchanged).
- Written by `remotion new` (default or `--renderer`) and by op `renderer-set`. Not carried by templates.

## Render record `out/build.json` (spec 082 fields + one)
- `path`: `"fframes"` | `"remotion"`, `gpu`, `stages` (082).
- `encoder` (new): `"nvenc"` | `"x264"` for fast path videos; absent on Remotion videos and on 082 fast path videos
  (read as `"x264"`). `reuse_plan`: when `encoder` differs from the current one → `("all", [], "drawn by the other
  encoder")`.

## Check cache `.studio/fframes-check.json`
- `{at, ok, part, fix, program: "bundled"|"hand-built"|null, version}`; used when `at` is under 10 minutes old and
  the config file has not changed since; `fframes status` always probes and rewrites it.

## Bundle (Windows side)
- `<LOCALAPPDATA>\claude-utube\ff\bundle\<version>\`: `studio-ff.exe`, FFmpeg DLLs, `LICENSE-ffmpeg.txt`,
  `LICENSE-fframes.txt`, `ff-manifest.json`.
- `ff-manifest.json`: `{version, src_hash, encoder: "nvenc", ffmpeg: "<build name>", licences: {file: spdx},
  files: {name: sha256}}`.
- `<LOCALAPPDATA>\claude-utube\ff\bundle.json`: `{version, dir, src_hash}`, written by the app after the copy is
  complete and checked (sha256).
- Program order in `ff.py`: `.studio/fframes.json → bin` (owner set, hand build) → `bundle.json` → `<win_dir>\bin`.

## Job input (app → worker → agent)
- `renderer` (optional): `"fframes"` | `"remotion"`; only for `engine: "remotion"`; absent = machine default.

## Edit op `renderer-set`
- `{op: "renderer-set", renderer}`; refused (`invalid`) for non-Remotion films, (`not_ready` + reason) when switching
  to fframes and the check fails; logged in `.check/edits.jsonl`.
