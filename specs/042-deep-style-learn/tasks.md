# Tasks: Deep style learning (042)

## Phase 1: Setup
- [ ] T001 Add deps flags `--depth` (onnxruntime + Depth Anything V2 Small ONNX into ~/.cache/claude-utube/models) and `--shots2` (torch CPU + transnetv2-pytorch) to `sh bin/studio deps learn`; CREDITS lines
- [ ] T002 [P] Test fakes: `STUDIO_DEPTH_FAKE` (depth from a grey ramp/stripes) and strip-labeler fake via `STUDIO_LABELER_FAKE` in tests/learn helpers

## Phase 2: US1 whole videos (P1)
- [ ] T003 Test: `probe.segments(d, 0)` = [[0, d]]; refset accepts 0/"whole"; new sets default whole (tests/learn/test_042_whole.py)
- [ ] T004 `refset.new_set`, `probe.segments`, `learn fetch --max-seconds whole` in tools/style-learn/sl/{refset,probe}.py, learn.py
- [ ] T005 Test + `learn whole <set>`: backup tgz of profile/analysis/style, set whole, reset states (sl/refset.py, learn.py)

## Phase 3: US2 strips + two-pass labels (P1)
- [ ] T006 Test: strips have 5 frames (3 under 1.5 s), one row image, kept after clean (tests/learn/test_042_strips.py)
- [ ] T007 `sl/strips.py` + `learn strips <set>`
- [ ] T008 Test: labeler v4 answer validation, two-pass agreement rule, disagreement review list (tests/filmcheck/test_labeler_v4.py)
- [ ] T009 `labeler.label_strips` (schema v4, ShotBench categories, camera move hint) in tools/filmcheck/labeler.py
- [ ] T010 `learn label` uses strips when present: pass A/B, agree, label-review.json + sheet; summary/grammar read agreed labels only (sl/shots.py, sl/summary.py)

## Phase 4: US3 measured depth (P1)
- [ ] T011 Test: depthmeasure on synthetic flat vs deep frames (layers, spread, fg, thirds, headroom) (tests/filmcheck/test_depthmeasure.py)
- [ ] T012 `filmcheck/depthmeasure.py` (onnxruntime, fake path), exit 3 message when missing
- [ ] T013 `learn depth <set>` writes `depth_m` per shot; `learn save` writes style `depth.measured.by_size` (sl/save.py)
- [ ] T014 Test + `qc depth` uses measured block (3 frames per film shot, newest clip), falls back to label rule without it (filmcheck/depthcheck.py, tests/filmcheck/test_depthcheck.py)

## Phase 5: US4 beats (P2)
- [ ] T015 Test + `sl/beats.py`, `learn beats --auto` (one Opus call per video; structure only; check-names) 

## Phase 6: US5 colour (P2)
- [ ] T016 Test + `sl/palette.py` (OKLab k-means, key, colour-script.jpg), `learn palette`, summary + style color.json

## Phase 7: US6 second cut detector (P3)
- [ ] T017 Test + `sl/cuts2.py`, merge rule in `shots`, `learn cuts` review/decide

## Phase 8: Polish
- [ ] T018 Docs: style-learn SKILL.md steps, tools/CLAUDE.md, CREDITS
- [ ] T019 Run all 8 suites
- [ ] T020 Re-learn whatif-long whole with the new steps; save bright-suburb --update; SC-001..SC-005 measured and written in quickstart.md
