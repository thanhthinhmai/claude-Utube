# Spec 070: learning steps on the GPU

**Branch**: `070-gpu-measure` · **Created**: 2026-12-15 · **Level**: Full (user: "Vậy làm luôn để tao chuyển")

## Why
Learning the whole IFNation channel (75 videos, 18.7 h, three parallel sessions) ran on the CPU. Spec 066 put the
learning *models* on the GPU, but `learn shots` still crashed on CUDA (TransNetV2 got CPU frames, so the sessions forced
`STUDIO_DEVICE=cpu`, more than 10 min a video), and `learn measure` and `learn camera` were never on the GPU or parallel.

## User story (P1)
As the studio owner learning a channel, I run the same `learn` steps and they finish several times faster on my RTX
card, with the same numbers as before.

**Acceptance**
1. `learn shots` runs TransNetV2 on CUDA without `STUDIO_DEVICE=cpu`; `shots.json` is identical to the CPU run.
2. `learn measure` computes the per-frame numbers in batches on the GPU; every column of `frames.csv` is within the
   CSV's rounding of the CPU path (≤ 1e-4; dx/dy ≤ 0.001 px), and the video profile's cuts, flashes, shot lengths and motion are equal.
3. `learn camera` measures the shots side by side; `camera.json` is identical.
4. `learn camera` on a set with a video that has no `shots.json` ends with code 2 and names the missing step
   (it ended with 0, so a step script went on as if done).
5. No GPU, no torch, or `STUDIO_DEVICE=cpu`: the CPU path, unchanged. `STUDIO_MEASURE_GPU=0` forces the CPU path of
   `learn measure` alone.

## Requirements
- FR-001 TransNetV2 frames are moved to the model's device.
- FR-002 `learn measure` batched GPU path (colour stats, histogram, thumbnail, phase correlation) with the CPU path as
  the reference; device chosen by `sl/device.py` (066).
- FR-003 `learn shots`: the scene-score pass runs alongside the model pass; shot stills (seek + focus + signature)
  run side by side; output order and content unchanged.
- FR-004 `learn camera`: transitions and shots measured side by side, order kept.
- FR-005 `learn camera` exits 2 when any video lacks a shot list.
- FR-006 Tests without a GPU (the batched code runs on torch's CPU device).

## Success criteria
- SC-001 On a real 19-minute reference (ifnation v01): `shots` ≥ 5× faster than the CPU-forced run, `measure` ≥ 2.5×,
  `camera` ≥ 1.3×, with identical `shots.json`/`camera.json` and `frames.csv` within rounding.
- SC-002 `sh tests/learn/run.sh` passes.

## Out of scope
GPU video decode (ffmpeg decodes at ~760 fps here, not the bottleneck), depth (ONNX) on the GPU, audio steps (066).
