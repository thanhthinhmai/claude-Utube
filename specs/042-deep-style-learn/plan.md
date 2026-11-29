# Implementation Plan: Deep style learning

**Branch**: `042-deep-style-learn` · **Spec**: [spec.md](spec.md) · **Research**: [research.md](research.md)

## Summary
Learn a reference set from whole videos, label shots from frame strips in two agreeing passes, measure depth and
colour per shot with local tools, build script beats aligned to shots, and add a second cut detector. Store the new
numbers in the style and use the same measures in `qc depth` / `qc shots` for films.

## Technical Context
- Python 3.12 (`tools/.venv`), ffmpeg, numpy, Pillow (present). New, optional, via `sh bin/studio deps learn --depth`
  / `--shots2`: `onnxruntime` (CPU) + Depth Anything V2 Small ONNX (~100 MB, cached in
  `~/.cache/claude-utube/models/`), `torch` CPU + `transnetv2-pytorch`.
- Claude calls: `claude -p` through `filmcheck/editor` like the labeler today, model from `filmcheck/models` (Opus 5.5).
- Tests: `tests/learn/` (unittest), `tests/filmcheck/`; fake labeler and fake depth model via env
  (`STUDIO_LABELER_FAKE`, `STUDIO_DEPTH_FAKE`) so suites need no network or models.

## Constitution Check
- VIII learn by measurement: every new number has a strip/frame reference ✔. II no guessing: camera move is measured,
  labels need two-pass agreement ✔. VI lib untouched ✔. Copyright: strips and transcripts stay in `references/`;
  beats hold structure only; `check-names` on outputs ✔. IX spec-kit for tools ✔. Opus-only ✔.

## Design
1. **Whole videos (US1)** — `refset`: `max_seconds` may be `"whole"` (stored as 0 → segments = [[0, duration]]);
   new sets default to whole; `learn whole <set>`: backs up `profile/`, `analysis/`, `style/` to
   `profile.bak-<stamp>.tgz`, sets whole, resets states so `measure → shots → strips → label → craft → camera →
   transcribe → sound → beats → depth → palette` rebuild. Streaming already (frames read in a pipe).
2. **Strips (US2)** — `sl/strips.py`: per shot 5 frames (3 under 1.5 s) at 320×180 → `profile/<v>/shot-strips/<sid>.jpg` (craft keeps `strips/`)
   (one row), kept after `clean`. `filmcheck/labeler.py` schema v4: `label_strips(strips, hints, order)`; answer per
   shot: `scale_start, scale_end, framing, angle, lens, lighting, composition, place, depth, layers, gestures`.
   Hints: measured focus, vanish lines, and the camera move from `camera.json` (kind, zoom %, drift) as facts.
   `learn label` runs pass A (frames in time order) and pass B (reversed order, different shot order); `agree`
   = same angle and scale within one step for start and end; disagreements → `profile/label-review.json` +
   `label-review-*.jpg`. Old single-frame path stays for styles without strips (FR-013).
3. **Depth (US3)** — `filmcheck/depthmeasure.py` (shared): `measure(frames) → {layers, spread, fg, thirds, headroom}`
   (median over 3 frames); reference: `learn depth <set>` writes per-shot numbers into `shots.json`; `learn save`
   writes `depth.measured.by_size {size: {n, layers, spread, fg: [p25, p50, p75], evidence}}` into the style's
   `shots.json`. `qc depth`: if the style has `measured`, `depth_shallow` uses measured numbers (block when spread <
   p25 **and** layers < p25, or fg < p25 when the reference p50 fg ≥ 0.15) on 3 frames per film shot (start/mid/end of
   the newest clip: build shots if newer than the animatic, else animatic); otherwise today's label rule.
4. **Beats (US4)** — `sl/beats.py`: one Opus call per video with words (time-stamped, inside `references/` only) and
   shot list → `profile/beats.json` in today's format plus `kind`; stats per beat. `learn beats <set> --auto`; the
   existing `--check` validates. Template/STRUCTURE numbers are recomputed by `learn craft-summary`.
5. **Colour (US5)** — `sl/palette.py`: OKLab k-means on strip frames → `shots.json → palette, key`; `color-script.jpg`
   per video; `summary.json → color {palette, by_part}`; `learn save` copies the set palette into the style.
6. **Second cut detector (US6)** — `sl/cuts2.py`: TransNetV2 cuts; `shots` merges: both → cut; ffmpeg-only within a
   text-card pop (flash/overlay rule) → not a cut; others → `profile/<v>/cut-review.json` + sheet; default keeps
   ffmpeg's decision until reviewed (`learn cuts <set> --set vNN:t=keep|drop`).

## Files
- `tools/style-learn/sl/{refset,probe,measure,shots,strips,palette,beats,cuts2,save,summary}.py`, `learn.py`
- `tools/filmcheck/{labeler,depthmeasure,depthcheck}.py`, `tools/studio/deps*` (deps flags)
- `tests/learn/test_042_*.py`, `tests/filmcheck/test_depthmeasure.py`, `tests/filmcheck/test_depthcheck.py`
- Docs: `.claude/skills/style-learn/SKILL.md` (steps 1, 1b, 1c), `tools/CLAUDE.md`, `CREDITS`

## Phases
US1 → US2 → US3 (MVP: whole + strips + measured depth, then re-learn whatif-long and unblock lie-sense) →
US4 → US5 → US6.
