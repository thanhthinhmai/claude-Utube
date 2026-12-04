# Tasks: qc shots never measures a blank frame of a Remotion film

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: User Story 1 - A blank drawing is drawn again (P1)

**Goal**: blank/black drawings in still mode are redrawn in a new browser; real dark/flat shots are still reported.
**Independent test**: `sh tests/remotion/run.sh` (test_blank_frames).

- [X] T001 [US1] Write tests in tests/remotion/test_blank_frames.py: one blank first draw recovered (SC-001); black from a frame onwards all recovered in one redraw call; genuine dark frame drawn again once and kept, listed neither as redrawn-recovered nor still blank; the same blank on the redraw → kept after 2 draws (consistent); black then blank then black → 3 draws, listed in still_blank; good frames → no draw call (SC-003)
- [X] T002 [US1] Implement tools/remotion/blankcheck.py: luma (ffmpeg signalstats YMAX−YMIN, YAVG), suspect (range < 80 or mean < 3), redraw(rows, draw, tries=2) per plan
- [X] T003 [US1] Wire tools/remotion/cli.py cmd_frames still branch: blankcheck.redraw with a new engine.run per try; add redrawn and still_blank keys to the JSON line (FR-004, FR-005: not in video mode)
- [X] T004 [US1] Print in tools/filmcheck/shotcheck.py after rmfilm.frames: "redrawn N blank frame(s) in a new browser: …" and "! still blank after 3 draws: …" only when non-empty (FR-004)
- [X] T005 [US1] Add a shotcheck test in tests/remotion/test_blank_frames.py: the Fakes frames result with redrawn keys prints the line, and passes with 0 problems

## Phase 2: Polish

- [X] T006 Document in tools/remotion/CLAUDE.md (qc shots line) and tools/CLAUDE.md is not needed (filmcheck behaviour unchanged)
- [X] T007 Run the five suites: sh tests/run.sh, sh tests/remotion/run.sh, sh tests/filmcheck/run.sh, sh tests/render/run.sh, sh tests/ae/run.sh (SC-004)
- [X] T008 Real check on films/thousand-days: qc shots --full in still mode (raw not current, or force still) shows no false block; measuring time ≤ 3 s extra (SC-003)

## Dependencies

T001 → T002 → T003 → T004 → T005 → T006 → T007 → T008
