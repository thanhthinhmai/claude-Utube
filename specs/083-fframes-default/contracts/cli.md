# Contracts: 083

## `sh bin/studio remotion new <film> [--whatif | --template <name>] [--renderer fframes|remotion]`
- No `--renderer`: writes the machine default; prints `renderer: fframes (gpu <name>)` or
  `renderer: remotion (<part>: <fix>)`. Never fails because of the check.
- `--renderer fframes` when the check fails: exit 4, message with the part and fix, no film written.
- `--renderer remotion`: no check.

## `sh bin/studio fframes status [--json]`
- New line/field `program`: `bundled <version>` | `hand-built <path>` | `missing`.
- New field `default`: `fframes` | `remotion` with `reason`.
- Exit codes as 082 (0 ready, 3 no GPU, 4 a part missing).

## `sh bin/studio remotion renderer <film> [fframes|remotion]`
- No value: prints the film's renderer and the last render's path, GPU, encoder, draw time.
- With a value: same as op `renderer-set` (exit 4 with the reason when fframes is not ready); prints that the next
  render draws the whole video.

## API
- `GET /api/v1/me` → `fframes: {ready: bool, message: str|null}`.
- `POST /api/v1/films` (New film) body `renderer?: "fframes"|"remotion"` (only with `engine: "remotion"`, else 422).
- `POST /api/v1/jobs/{id}/actions` op `renderer-set` `{renderer}` (owner of the job only).
- `GET /api/v1/jobs/{id}/steps` → Video/render block gains `renderer`, `last: {path, gpu, encoder, draw_s, at}`.

## Windows bundle (installer ↔ core)
- `resources/ff/ff-manifest.json` as data-model; the app copies to `bundle\<version>` and writes `bundle.json` last.
- The core never writes into `bundle\`; it only reads `bundle.json` and the files.
