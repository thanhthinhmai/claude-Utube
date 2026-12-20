# CLI contract (additions)

`sh bin/studio board build <film> [S1,S2 | --chapter C01 | --all]`
- Remotion film: flipbooks of the named shots, or of every stale shot. Prints `✓ Board flipbooks: S3, S7 → films/<f>/board (n s, x s per shot)` and, when a shared part changed, `reaches: S3, S7, S120 (Bed)`.
- Exit 0 ok · 2 bad input · 3 software drawing (stop and ask) · 1 drawing failed.

`sh bin/studio board check <film> [S#] [--item <id> --pass | --fail "<what>" --at x,y]`  
Items per engine (`board check <film>` lists them). For Remotion the 11 What If points are written to selfcheck too.

`sh bin/studio board status|send|note … <film>`: unchanged.

`sh bin/studio remotion render|fix <film> …`: with the Board point on, exit 2 `the Board is not approved: S3 changed since approval …` unless exempted (`qc except <film> S3 board --reason …`, owner only).

`sh bin/studio remotion new <film>`: writes `film.json → "board": true`.
