# Research: Deep style learning (2026-11-28)

Web research by an Opus agent, checked against the studio's constraints (CPU only: Intel UHD 730, 11 GB RAM under
WSL2; free; licence must allow the studio's use; Opus-only for Claude calls).

## R1 Cut detection
- **Decision**: keep the ffmpeg scene-score detector; add **TransNetV2** (MIT) beside it; cuts found by only one go
  to a review sheet (US6).
- Why: TransNetV2 87 % vs PySceneDetect 65.5 % segmentation accuracy (CineTrans, arXiv 2508.11484) and it catches
  dissolves; PySceneDetect adaptive ≈ 91.6 F1 on hard cuts but ≈ 24 F1 on fades. Input 48×27 px → faster than
  real time on CPU.
- Rejected: AutoShot (+1–4 F1, checkpoint only on Baidu Netdisk), OmniShotCut (no code).
- Packaging: the PyTorch port with the converted weights (`transnetv2-pytorch`, MIT), CPU torch, installed by
  `sh bin/studio deps learn --shots2`. If unavailable the tier is skipped with a message (P3).

## R2 Shot scale, angle, movement
- **Decision**: keep Opus as labeler; feed a **strip of 3–5 frames per shot** (first, ¼, ½, ¾, last; 3 under 1.5 s);
  ShotBench categories (shot size, framing, angle, lens, lighting type/condition, composition); measured camera
  move given as a fact; **two passes** with different frame orders, keep agreeing labels only.
- Why: ShotBench (NeurIPS 2025, arXiv 2506.21356): best general VLM < 60 %, fine-tuned ShotVL ≈ 65 %; CameraBench
  (arXiv 2504.15376): VLMs fail on geometric moves (pan/truck/zoom), so moves stay measured by optical flow.
- Rejected: ShotVL locally (too slow on CPU, no licence file); CineScale/MovieShots (research-only live action).
- Claude vision: up to 100 images per request; > 20 images caps each at 2000 px. Strips are one image per shot
  (5 × 320×180 = 1600×180), 8 strips per call.

## R3 Depth and staging
- **Decision**: **Depth Anything V2 Small** (Apache-2.0; Base/Large/Giant are CC-BY-NC, not used), ONNX on CPU
  via `onnxruntime`, 518 px input. Per shot (3 frames): layer count (peaks of the smoothed depth histogram),
  spread (p95 − p5 of normalised inverse depth), foreground share (pixels in the nearest layer), subject position
  (centroid of the largest near blob → distance to the nearest thirds line, headroom).
- Cost: ≈ 0.3–1 s per frame → ≈ 1–2 h for ≈ 3,000 reference shots × 3 frames, once; a 163-shot film ≈ 5–10 min.
- Risk: flat 2D art can be ambiguous → compare only like with like (same tool on reference and film); calibration
  test pairs (flat vs deep plate of the same set) in the test suite.

## R4 Colour
- **Decision**: k-means (k = 5) in **OKLab** on the 3 strip frames of each shot, numpy only (no new dependency);
  lighting key (luma p5/p50/p95, contrast, warm/cool = mean b of OKLab); colour-script strip per video.

## R5 Script structure
- **Decision**: whole-video Whisper words (the studio's `small.en`, already used); beats by one Opus call per video
  on the transcript with word times and the shot list; tags: hook, promise, escalation, turn, payoff, ending,
  recap, other. Stats per beat from words and shots (wpm, pauses > 300 ms, cut rate, shots).
- Retention frameworks (practitioner write-ups only) are candidate tags, not rules. Only structure is written.

## R6 Acting
- Pose models (DWPose/RTMPose) generalise poorly to cartoons (SDPose, arXiv 2509.24980): **out of scope**. The
  existing craft step (flow after camera compensation) and the strip labels' gesture count cover it.

## R7 Watching long video
- Gemini would be a second provider (Opus-only rule) → rejected. Local Qwen2.5-VL too slow on CPU.
- **Decision**: layered sampling: strips per shot (all shots) + contact sheet per beat (overview) + clip pass only for
  disagreements; each beat's transcript goes with its strips when beats are built.
