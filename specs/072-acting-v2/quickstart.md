# Quickstart: validate acting v2

1. Tests: `sh tests/remotion/run.sh` (incl. `test_acting.py`: pure functions, old path identical, CLI on a fake film).
2. Reference: `sh bin/studio remotion acting-learn ifnation-reborn --n 60` → `references/ifnation-reborn/profile/acting.json`
   (rates, `narration_mouth_share`, `narration_default`).
3. coin-flip part 1 (film data, not in git): `withActing` in `episode/index.tsx`, `nameLook` in `coin_cast.tsx`,
   `liven` in `Who`/`poseOf`, `speak` and `keys[].who` for S1–S60.
4. `sh bin/studio remotion acting coin-flip --shots S1-S60 --probe-only` → exit 0 (SC-002/003/004).
5. `sh bin/studio remotion build coin-flip --shots S1,S12,S30` → look at stills (no prop left behind, faces read).
6. Back up master 2; `pgrep -af "cli.py render"` empty; `setsid nohup sh bin/studio remotion fix coin-flip S1,…,S60 &`
   → GPU (exit 3 = software: stop, ask).
7. Cut part 1: `ffmpeg -ss 0 -to 118.67 …` → `out/review/coin-flip-p1-v2.mp4`; check cut frames equal master 2's.
8. `sh bin/studio remotion acting coin-flip --shots S1-S60` → `rates.json` summary: ours ≥ 0.7 × ref (SC-001).
9. Old film unchanged: render a few frames of an existing film (no `withActing`) before/after → pixel-equal (SC-005).
10. Send p1 (before), p1-v2, `out/acting/sbs.mp4` to the owner; wait for approval (SC-008).
