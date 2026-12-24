# HANDOFF: 082 fframes render path (2026-12-24)

Branch `082-fframes-render` (from main 901a7ad). Nothing committed yet. Owner's own uncommitted files (my-styles/bright-suburb/*, camera-book/, .vscode/, specs/078-autopilot/HANDOFF.md, tools/render/xwin.py, …) must stay out of the commit: add only named files.

## Status
T000–T028 done, T029 suites pass, T030 table below. Nothing committed.

## Done (MVP, T000–T018)
- Constitution 4.2.0 (VII: a Remotion film's video is drawn by Chrome or by fframes, per `film.json → renderer`).
- `tools/fframes/`: crate `studio-ff` (fframes =1.5.0, Skia Vulkan), `ff.py` (`fframes status|config|build|fonts`), `CLAUDE.md`. Built on the owner's machine: `C:\Users\APC\AppData\Local\claude-utube\ff\bin\studio-ff.exe`, FFmpeg 9.0.2 shared at `C:\Users\APC\fframes-test\ffmpeg-n9.0.2-…-shared-9.0` (in `.studio/fframes.json`).
- `tools/remotion/svg/` (Node bundle + markup→SVG + frames entry), `tools/remotion/ffpath.py`, routing in `engine.py` (`browser(doc)`, `_run_ff`), `fixer.py` (record `path/gpu/stages`, `reuse_plan` "drawn by the other path"), `film.renderer()`; `bin/studio fframes`.
- Tests: `tests/remotion/test_ffpath.py`, `test_ffconfig.py`, `test_ffsvg.py` (+ `fffake.py`, `ffsvg_harness.mjs`); `rmfake.py` browser fake takes args. `sh tests/remotion/run.sh`: 295 OK before the font fix; the 23 ff tests OK after it (whole suite not re-run since).

## Live run (T018): `films/coin-flip-ff`
Copy of coin-flip without out/board/design/publish; `film.json` has `"renderer": "fframes"`, `method`/`workflow`/`board` removed and only the Script point on (test copy only, so the gates do not block a timing run). 29 164 frames, 16 min 12 s.

| | fframes | Remotion (same film, GPU) |
|---|---|---|
| drawing the 81 parts | 960 s | 3 542 s / 4 182 s (`films/coin-flip/out/draft*.log`) |
| whole command (bundle, parts, sound, mux, master, loudness) | 1 331 s | ≈ 3 800 s (estimate) |
| stages | svg 124 s · transfer 28 s · draw 798 s · sound 58 s | |
| master | −14.4 LUFS, −1.33 dBTP | −14.4 LUFS, −1.38 dBTP |

- SC-001 (≥ 3× on a range): met (probe 110 s → 26 s; whole parts 3.7–4.4×). SC-002 (< ⅓ whole film): drawing 0.23–0.27, whole command ≈ 0.35 (bundle + sound + master are the same work on both paths).
- SC-004 loudness: met.
- SC-003 picture, 315 shots (mid frame, Remotion still drawn now from the same code, full size): median SSIM 0.966 raw / 0.995 after a 2 px blur; 15 shots < 0.97 after blur. Cause of the low ones, checked on S207, S267, S92: unnamed extras get their acting seed from `React.useId()` (`kit/actface.ts`, `seed = hash(name ?? uid)`), and the client ids of Chrome differ from the server ids of Node, so extras glance, blink and bob at other times. Picture, camera, main cast and text are the same. Two Remotion batches agree with each other (0.991), so this is a client/server difference, not noise.
- Grain (`epGrain`) draws the same (flat grey: Y 49.41 vs 49.34); a Remotion still at scale 0.5 shows coarser grain, so compare at scale 1.
- Contact sheet of 24 cuts (start, middle, end): no black or broken frame, text and bubbles drawn, continuity across cuts fine. `build.json → black: []`.

## Bugs found and fixed on the live run
1. Text vanished: the film writes `Fredoka, sans-serif` (never loaded), `Arial`, `monospace`. fframes maps generic families to Arial/Times New Roman/Courier New and drops text when missing. `fframes fonts` now writes this machine's DejaVu faces renamed to those families (`ff.rename_font`). research R4 addendum.
2. `cmd.exe` quoting from WSL: arguments passed as a list, env via `WSLENV`.

## US2/US3 results (T019–T024)
- Fix on the fast path redraws the whole part (≈ 300 frames) that holds a shot and splices at part edges: fframes puts a key frame only at the start of each clip, and one clip per shot cost ≈ 3 s each (5 clips 32 s against 16 s for one).
- Bug found: fframes leaves the SAR unset, so `splice.py` saw other `vparams` and re-encoded the whole film (587 s). Fixed in `ffpath._tag_sar` (`h264_metadata=sample_aspect_ratio=1/1`, no re-encode).
- Live fix (T021): `remotion fix coin-flip-ff S20,S200` took 318 s (drawing P3 and P48: 26 s each, sound 62 s), `exact: True`. framemd5 over 29 164 frames: 589 changed, all inside P3 (970–1286) and P48 (17278–17778); every frame outside is identical.
- Extras' seeds: `ActingFrame.seq` (`kit/actctx.ts`, `acting.tsx`, `actface.ts`) replaces `React.useId`; S207/S267/S92/S205 went from 0.84–0.90 to 0.993. **Kit change**: coin-flip, coin-flip-acts, coin-flip-sheet and coin-flip-ff redraw in full on their next render, and their unnamed extras move at other times than in the approved video.
- ffcompare (T024): coin-flip-ff 30 frames min 0.9842 / median 0.9900; paper-plane (3D camera, depth blur, 13 shots so 13 frames) min 0.9835 / median 0.9874. Sheets show no halo, depth blur and rim glows match.
- Bench 6400–6699: Remotion 93.3 s, fframes 17.5 s, 5.33× (`out/ffcompare/bench.json`).

## Success criteria (T030)
| SC | Result | Numbers |
|---|---|---|
| SC-001 ≥ 3× on 6400–6699 | passed | 93.3 s → 17.5 s, 5.33× |
| SC-002 whole film < ⅓ | passed (partly by the letter) | 1 331 s whole command; spec's estimate from the bench (one range, not three) 29 164/300 × 93.3 ≈ 9 070 s → 0.15. Against the real Remotion draft logs: drawing 960 s vs 3 542–4 182 s (0.23–0.27), whole command ≈ 0.35. Frame count as timeline |
| SC-003 SSIM ≥ 0.97, median ≥ 0.98, no halo | passed | above |
| SC-004 loudness ±0.5 LU, peak ±0.5 dB | passed | −14.4 / −14.4 LUFS, −1.33 / −1.38 dBTP |
| SC-005 fix changes only the 2 shots | partly | frames outside the 2 redrawn parts identical; inside the parts the neighbour shots are re-encoded (most frames identical, as drawn by the same code). Design choice, see US2 |
| SC-006 no GPU / missing part stops < 30 s | passed (tests) | `test_ffpath`, `test_ffconfig`: exit 3 / 4 before any frame, old master untouched |
| SC-007 films without the key unchanged | passed | `tests/remotion/run.sh` 315 OK; kit acting change affects only films that import `engine/acting` |

Suites (T029): `tests/remotion/run.sh` 315 OK · `tests/run.sh` 87/87 · `tests/filmcheck/run.sh` 615 OK · `tests/online/run.sh` 294 with 2 timing failures under load; both re-run alone OK (`test_plan_run` 14, `test_publish_step` 5).

## Open
- Extras' seeds fixed by the kit change above (owner should know the 4 coin-flip films redraw).
- The first render stopped at part 37 when the session ended (process gone, no error); a resumed render redrew parts 34–37. Not investigated.
- `STUDIO.titleFont` file from `public/` is not copied to the fonts folder yet (research R4); coin-flip has none.
- Next (owner): roadmap step 2, try the fast path on 1–2 new real films; step 3, a new spec for fframes as default on Windows (installer, LGPL FFmpeg, constitution). Commit/PR when the owner asks.

## Commands
- `sh bin/studio fframes status` · `sh bin/studio remotion render coin-flip-ff --fresh` (≈ 22 min).
- Tests: `python3 -m unittest discover -s tests/remotion -t tests/remotion -p "test_ff*.py"`, then `sh tests/remotion/run.sh`.
- Comparison files: `/tmp/claude-1000/s/335970951290/scratchpad/cmp/` (ssim.json, rm/, rm1/, ff/, cuts.png).

## Roadmap step 2: trial on other delivered films (2026-12-24, after merge #106)
Test copies `films/firefly-path-ff`, `films/ifn-full-ff` (`"renderer": "fframes"`, method/workflow/board removed, Script point only). No credit spent.

| Film | Kit parts | Draw | Remotion | Picture (SSIM min / median) |
|---|---|---|---|---|
| firefly-path, 60 s, 1 800 frames | cam | 68 s | 332 s (its draft log) → 4.9× | 0.982 / 0.989 (13 shots) |
| ifn-full, 16 min, 28 475 frames, 351 shots | cam, follow, walk, long episode | 815 s (svg 124 · transfer 31 · draw 645 · sound 56) | bench 9000–9299: 29.1 s vs 8.1 s → 3.6× | 0.984 / 0.991 (30 frames) |

- ifn-full master: −14.4 LUFS, −1.36 dBTP, loudness OK, report-long written.
- No unsupported element in either film.
- firefly-path takes its sound from `sound mix` (out/mix.wav), not from `render`: the copy had no out/, so `wi master` failed on a silent track (loudnorm −inf). Same on the Remotion path; not a fast-path fault. Muxed the original mix by hand for the trial file.
