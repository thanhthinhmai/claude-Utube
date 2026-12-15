# Quickstart: 067 validation

1. `sh bin/studio learn captions ifnation-reborn` → `references/ifnation-reborn/profile/v01/captions.json`, markers include music, crying, laughter, screaming, snorts (15 in the pasted transcript).
2. `sh bin/studio learn lines ifnation-reborn` → `lines.json`; SC-001: compare `said` of the 23 shots in `profile/rep.json` with `profile/rep-lines.json` (≥ 90 % share a sentence).
3. Add `follow` to `films/ifn-follow/episode/episode.json` (from `rep.json` ids + the sea override with why), `sh bin/studio remotion follow ifn-follow` → SC-002 against the current `follow.tsx` numbers (do not `--write` on the delivered film without a backup).
4. `sh bin/studio remotion compare ifn-follow` → SC-003: 23/23 moves, same out-of-tolerance list as `profile/follow-compare.json`.
5. `sh bin/studio remotion strip ifn-follow --shots S4` and `remotion sbs ifn-follow` → files written.
6. `sh bin/studio remotion words ifn-follow`; add `keys` for S4 (`hand` at 9) → `qc plan` passes; set frame 62 → reports `rm_key_word` (SC-005).
7. `sh bin/studio remotion sound-suggest ifn-follow` → per shot kinds, densities, markers, library names.
8. `sh tests/remotion/run.sh` includes the replay of 2026-12-14 (SC-004); real: `sh bin/studio film push ifn-follow` on the owner's machine reports "in sync" (record written by the first guarded push after a pull).
9. All suites (SC-007).
