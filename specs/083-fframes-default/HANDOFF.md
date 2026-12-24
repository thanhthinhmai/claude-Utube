# HANDOFF: 083 fframes default

Branch `083-fframes-default` (from main 255ed83). Nothing is committed yet. Constitution 4.3.0 (principle VII) is approved.

## Done
- T000–T016, T018–T021: the fast path encodes with NVENC; the program order is config bin → app bundle → hand build; new Remotion films get `fframes` by default (with the reason when not); `remotion renderer`; op `renderer-set`; the app has a renderer choice on New film and a line plus a switch on the Video panel, and `/me → fframes`; `desktop/ffbundle.js` and the installer resources; the CI job `fframes-win` and the workflow `fframes.yml`; `credits-check --ff`; CREDITS; docs (guide 06, CLAUDE.md files).
- T022: the test suites (see below).

## Still open
- **T017 (live CI and installer)**: push the branch → `fframes.yml` builds on windows-latest (costs CI minutes, publishes nothing). The installer path runs only in `desktop-release`, which is a release, so it is the owner's call. After installing: `fframes config --bin ''` and move the hand build aside, then `fframes status` must show `program: bundled …`, and render `firefly-path-ff`.
- SC-004 on a clean machine with no build tools: only the owner can check this.

## Success criteria
| SC | Status | Evidence |
|---|---|---|
| SC-001 | ✓ CLI and template, ✓ app (test) | `remotion new t083a` → `renderer: fframes (gpu RTX 5060)`; `test_ffdefault`, `test_renderer`; the agent passes `--renderer` |
| SC-002 | ✓ | `test_ffdefault`: a failing check records `remotion` with a reason; `--renderer fframes` on a failing machine gives exit 4 and makes no film |
| SC-003 | ✓ | Remotion suite 335 OK; films with no `renderer` are unchanged |
| SC-004 | ◐ on the owner's machine | coin-flip-ff NVENC: SSIM 30 stills min 0.9884 / median 0.9916; 300 frames 16.9 s vs Remotion 95.9 s (5.67×); program built against the LGPL FFmpeg (`encoders` → nvenc true, x264 false). Clean machine: owner |
| SC-005 | ✓ | the check takes 0.33 s live (cached 10 min); test < 5 s |
| SC-006 | ✓ (local) | `credits-check --ff` rejects GPL or unnamed parts; tested; CI runs it in `fframes-win` |
| SC-007 | ✓ | one action (`renderer-set`); the next render's record shows `why_full: drawn by …` / encoder; tested both ways |

## NVENC numbers (coin-flip-ff, 29 164 frames)
- Full redraw ("drawn by the other encoder"): svg 110.7 s, transfer 27.2 s, draw 362.9 s (x264: 798 s), sound 57.4 s.
- `fix S20`: 140 s in all; part P3 (970–1286) drawn in 2.5 s; exact splice; framemd5 shows 317 frames changed, all inside P3.
- Bitrate 20.1 Mbps (Remotion 23.7), High profile, yuv420p, bt709.

## Tests
`sh tests/run.sh` 87/87 · `sh tests/remotion/run.sh` 335 OK · `sh tests/ui/run.sh` 140 OK · `sh tests/online/run.sh` 303 OK (2 skipped) · `sh tests/filmcheck/run.sh` 615 OK (3 skipped) · `cd desktop && npm test` 59 pass

## Traps
- The desktop app runs `STUDIO_MODE=online` with `RUNNER=local`: the "team server → Remotion" rule must check `RUNNER`.
- `/me` must not wait for the GPU probe: `ff.peek()` plus a refresh in the background.
- Windows cannot replace a running exe: `fframes build` refuses while a render holds the lock; the bundle keeps the version in use.
- The `src_hash` must strip `\r`, or a Windows checkout looks stale.
- The edit `base` must be 16 characters (`_renderer_base`).
- The renderer switch is shown when the job is open and waiting, not with `canEdit("shots")` (workflow films skip Shots).

## Owner machine
- `.studio/fframes.json → ffmpeg_dir` now points to the LGPL FFmpeg (`C:\Users\APC\fframes-test\ffmpeg-n9.0.2-…-lgpl-shared-9.0`); the hand build in `<win_dir>\bin` uses NVENC. The GPL folder is still there and unused.
- `films/coin-flip-ff/episode/k01.tsx` has the test comment `// specs/083 T005 fix test`.
