# Tasks: Front-facing walk (068)

- [X] T001 [US1] `frontWalk` and `feetCrossed` in `tools/remotion/kit/walk.tsx` (own import path `../../engine/walk`, counted in the kit hash only for films importing it: `film.uses_walk`)
- [X] T002 [US1] `tests/remotion/test_frontwalk.py`: 600 frames × facing ±1 × speeds 0, 0.5, 1: never crossed, legs straight, period 10, stop eases (SC-001)
- [X] T003 [US1] ifn-follow: find every walking shot, switch to `frontWalk`, `feetCrossed` 0 on all frames of those shots; CPU stills; strips vs reference (SC-002)
- [X] T004 [US1] Self-check, `remotion fix` the changed shots on the GPU, scans, compare strips
- [X] T005 Docs: `tools/remotion/CLAUDE.md`, skill film-make (front walk line); run `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh` (SC-003)
- [X] T006 [US1] Standing pose (user, 2026-12-15): `standFront` + opt-in `Pose.toes` in `rig.tsx` (absent = old drawing); ifn-follow `P` wraps it; tests in `test_frontwalk.py`; full GPU re-render
