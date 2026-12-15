# Plan: Front-facing walk (068)

**Stack**: Remotion 4.0.530 kit (TypeScript/React SVG) `tools/remotion/kit/rig.tsx`; Python tests in `tests/remotion` run TS through the existing node harness (`tests/remotion/camjs.py` pattern).

## Constitution check
- VI (no `lib/` edits): ok. VII (engine per film): kit change through a spec, additive; films not calling it draw the same frames. Kit edits only in this spec, not inside film jobs.
- Owner-only exemptions / paid calls: none (no credit used).

## Design
- `frontWalk(t, o)` in `kit/walk.tsx` (not in `rig.tsx`: editing rig.tsx would change every film's kit hash and force full re-renders; imported as `'../../engine/walk'`, counted only for films importing it), pure function of the frame: `o = { facing=1, speed=1 (0..1), period=10 (frames a step), amp=11 (deg a leg tilts out), stance=3 (deg both legs out at rest), scale=1 }` → `Partial<Pose>`:
  - phase φ = π·t/period; left out by `stance + amp·speed·max(0, sin φ)`, right by `stance + amp·speed·max(0, −sin φ)`; angles written as outward for the facing (`legL.a = −out·facing`, `legR.a = +out·facing`, since joints use `x = facing·sin a`); `b = 0` (straight legs).
  - sway: hips shift toward the standing leg `dx = 3·scale·speed·sin φ`, tilt `±1.5°·speed`, headTilt opposite `∓1°`.
  - Returns no arm angles, x is an offset to add (`dx`), never an absolute position.
- `feetCrossed(pose)`: uses `joints(pose)`: true when the left foot's end x ≥ the right foot's end x (in local space) — legs crossed or stacked.
- ifn-follow: replace the film's own front steps (`stepW` in set_beach and similar in other walking sets) by `frontWalk`; keep travel paths, timings, keys; re-render changed shots with `remotion fix`.

## Files
- `tools/remotion/kit/rig.tsx` (+ export through `kit/index.ts`, already `export *` from rig)
- `tests/remotion/test_frontwalk.py` (node run of the kit function)
- `films/ifn-follow/episode/set_*.tsx` (film, not in git)
- `tools/remotion/CLAUDE.md`, skill film-make one line
