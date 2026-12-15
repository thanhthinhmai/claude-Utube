# Research: Parallel Remotion render (069)

Measured 2026-12-15 on the owner's machine (RTX 5060 through WSLg D3D12/ANGLE, 12 cores, 48 GB RAM), ifn-full frames
16480–17339 (860 frames, S210–S220, includes the S214 full-frame colour-matrix flashback), one bundle, GPU renderer.
Scripts: `tabs_measure.py`, `proc_measure.py` (scratch, not kept).

## R1 Tabs in one browser (Remotion `concurrency`) — rejected
| tabs | seconds | fps | black | frozen | PSNR vs 1 tab |
|---|---|---|---|---|---|
| 1 | 78.3 | 11.0 | 0 | 0 | — |
| 2 | 79.8 | 10.8 | 0 | 0 | 50.3 dB |
| 3 | 83.0 | 10.4 | 0 | 0 | 50.3 dB |
| 4 | 90.2 | 9.5 | 0 | 0 | 50.4 dB |

No gain: the tabs of one browser share its single GPU process, which serialises the drawing; more tabs only add
overhead. `render.mjs` keeps `concurrency: 1`.

## R2 Separate browsers on separate parts — chosen
Same range cut into N slices, each slice one `render.mjs` (own node, own browser, own GPU process), in parallel:

| browsers | seconds | fps | speed | black | frozen | PSNR vs 1 |
|---|---|---|---|---|---|---|
| 1 | 78.3 | 11.0 | 1.0× | 0 | 0 | — |
| 2 | 52.8 | 16.3 | 1.5× | 0 | 0 | 50.3 dB |
| 3 | 40.9 | 21.0 | 1.9× | 0 | 0 | 49.6 dB |
| 4 | 38.6 | 22.3 | 2.0× | 0 | 0 | 49.4 dB |

PSNR ≈ 50 dB = same pictures (encoder noise only, x264 at crf 16). The 4th browser adds 6 % for one more GPU
process (more exposure to the WSLg large-blur trap), so **DEFAULT_WORKERS = 3**.

Decision: `engine.run_parallel` (bundle once alone, then a thread per group, each `engine.run`), `render` gives each
300-frame part to a worker, `fix` splits the shots into `workers` groups of about equal frames. The stage is built
under a lock. Setting: `STUDIO_RM_WORKERS`, `config render-workers <n>` (1–6).

## R3 Self-check signatures
`sigs` on ifn-full (351 shots, 14 chapter files) takes ~2 min (helper declarations parsed per shot). `--pass all`
called it once per shot (> 30 min, stopped). Now once per command: 2 min.

## Full-film check (SC-001)
ifn-full whole draft, 81 parts of ~300 frames, GPU:
| run | workers | drawing time | per part | black | frozen (≥ 2 s) |
|---|---|---|---|---|---|
| draft 1 (main, before 069) | 1 | ≈ 3 640 s (incl. a second render racing it by mistake for part of the time; clean single-run pace ≈ 45 s/part) | ≈ 45 s | 0 | 0 |
| draft 2 (069) | 3 | 1 396 s | ≈ 17 s | 0 | 0 |

≈ 2.6× on the whole film (parts of a whole film overlap their start-up better than the 860-frame slices of R2).
SC-001 met (≥ 2×, no black or frozen frames; pictures equal per R2).
