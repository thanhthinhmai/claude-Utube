# Implementation Plan: qc shots never measures a blank frame of a Remotion film

**Branch**: `053-qc-blank-frames` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

After `remotion frames` draws the qc frames in still mode, measure each frame's luma range with ffmpeg `signalstats`; frames that look blank or black are drawn again together in a new browser process (a new `engine.run` = a new node + Chrome), up to two more times, keeping the drawing with the largest range. The result lists `redrawn` and `still_blank`; `qc shots` prints one line when they are not empty. Video mode (frames cut from the raw video) is untouched.

## Technical Context

**Language/Version**: Python 3.12 (studio tools), ffmpeg (already required)
**Primary Dependencies**: none new
**Storage**: frames in `films/<film>/.check/shots/` (unchanged); the kept drawing is the file, so the specs/051 baseline hash is of the kept drawing (FR-006 needs no extra code)
**Testing**: unittest in `tests/remotion/test_blank_frames.py` (fake draw function, PIL images; no Chrome), runs in `sh tests/remotion/run.sh`
**Target Platform**: Linux/WSL2, macOS
**Project Type**: studio CLI tool
**Performance Goals**: measuring 187 frames ≤ 3 s (one ffmpeg call per frame, ~10 ms each)
**Constraints**: do not change `tools/remotion/kit/`, `tools/remotion/wi/` or `lib/`
**Scale/Scope**: 3 files changed, 1 test file

## Constitution Check

- I/IX Spec-kit for studio software: yes (this spec).
- II No guessing: thresholds measured on `thousand-days` (good frames ≥ 120 range; dark titles ~238); root cause not reproducible, stated in spec Assumptions.
- IV Measurable: SC-001..004 checked by tests and the five suites.
- V Simple: one small module, one call site, one print line.
- VI `lib/` untouched; kit and wi untouched.
- VII Engines: Remotion only (the AE and page engines do not draw qc frames this way).

Gate: pass.

## Design

- `tools/remotion/blankcheck.py`
  - `luma(path) -> (range, mean)`: ffmpeg `signalstats`, YMAX−YMIN and YAVG of the image.
  - `suspect(path) -> bool`: range < 80 or mean < 3 (`RANGE_MIN`, `MEAN_MIN`).
  - `redraw(rows, draw, tries=2) -> {"redrawn": [...], "still_blank": [...]}`: rows `[(frame, out)]`; for suspect outs, `draw(subset)` writes each into `<out>.try<k>.jpg` paths (new browser each call), keep the largest range by moving it onto `out`; stop when none suspect or tries used; a frame whose draws are alike (range within 2) is genuine and leaves the suspect list.
- `tools/remotion/cli.py` `cmd_frames`: in the still branch, after `engine.run`, call `blankcheck.redraw` with `draw = lambda sub: engine.run(doc, [still jobs for sub], engine.browser())`; add `redrawn`, `still_blank` (frame keys) to the printed JSON.
- `tools/filmcheck/shotcheck.py`: after `rmfilm.frames`, print `  redrawn N blank frame(s) in a new browser: S99, …` and, if any, `  ! still blank after 3 draws: …` (look at them).

## Project Structure

```text
tools/remotion/blankcheck.py      new
tools/remotion/cli.py             cmd_frames
tools/filmcheck/shotcheck.py      one print block
tests/remotion/test_blank_frames.py  new
```
