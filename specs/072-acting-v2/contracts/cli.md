# Contract: CLI

## `sh bin/studio remotion acting <film> [--shots S1-S60|S3,S7] [--video F] [--no-label] [--probe-only]`
Review of the acting in motion (US3). Writes `films/<film>/out/acting/` (see data-model): `sbs.mp4`, `flip-*.jpg`,
`sheets/`, `rates.json`, `report.md`, `probe.json`. Prints the table: shot · ours (mouth/face/pose per s) · ref · ratio · flag.
- `--video`: the video to read (default: newest of `out/<slug>-final.mp4`, `out/<slug>-raw.mp4`).
- `--probe-only`: only the exact checks (Node, < 10 s), no video, no Claude.
- `--no-label`: sheets, sbs and flipbooks without the labeler.
Exit: 0 done (flags are warnings) · 1 probe failure (SC-002/003/004 counts printed with shot ids) · 2 bad input
(film not Remotion, no `withActing`, unknown `who`) · 3 labeler unavailable (the rest is still written).

## `sh bin/studio remotion acting-learn <set> [--videos v01,v02] [--n 60]` (tools/remotion/actlearn.py)
Labels up to `n` reference shots with the same sheets and labeler; writes `references/<set>/profile/acting.json`.
Exit 0 · 2 set not learned (no shots/words).

## Workflow (film-make skill, Remotion character films, after the draft and before master)
`remotion acting <film> --shots <part>` → watch `sbs.mp4` and the flipbooks → fix flagged shots → `fix`.
