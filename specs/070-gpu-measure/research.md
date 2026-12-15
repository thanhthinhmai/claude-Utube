# Research 070

## R1 Where the time goes (one 19-min AV1 720p reference, ifnation-ch2 v01, RTX 5060, 2026-12-15)
`learn measure`, 60 s of video, CPU path: 1,800 frames in 22.6 s (≈ 90 fps → ~6 min a full video). `color.frame_stats`
9.5 s (47 %), FFT spectrum + shift 2.9 s, thumbnail 2.1 s, ffmpeg read 1.5 s. Plain ffmpeg decode of the same 60 s:
2.4 s (≈ 760 fps), so decoding is not the bottleneck: GPU decode (NVDEC) not needed.

`learn shots` with TransNetV2 on CUDA (fixed): 220 s. Model 20 s; its ffmpeg frame read 68 s; scene-score ffmpeg 39 s;
345 still seeks 43 s; focus 21 s. Before the fix the sessions forced the CPU: > 10 min.

`learn camera`: 237 s; per shot ffmpeg reads (~110 s), OpenCV LK flow + corners (~92 s), transition test 35 s.

## R2 Results after the change (same video)
| Step | Before | After | Output |
|---|---|---|---|
| measure (60 s cut) | 16.9 s | 6.3 s | rows within 1e-4 (rounding), profile equal |
| measure (whole 1,128 s, 33,837 frames) | ~376 s (90 fps) | 54.6 s | vs the CPU session's frames.csv: dx ≤ 0.001 px, other columns ≤ 1e-4 |
| shots | > 600 s (CPU) / 220 s (CUDA fix only) | 86 s | `shots.json` identical |
| camera | 237 s | 158 s | `camera.json` identical |

## R3 Decisions
- Batch phase correlation in float64 after a float32 grey/window, as numpy does (`np.fft` works in float64): same
  argmax and sub-pixel offsets. Colour stats in float32 as the CPU code.
- Threads, not processes: the work is in ffmpeg subprocesses and OpenCV/torch calls that release the GIL.
