# Tasks: fframes vẽ mọi hình của phim Remotion

**Input**: `specs/084-fframes-stills/` (spec.md, plan.md, research.md). Test là bắt buộc (hiến pháp IV).

## Phase 1: Nền
- [X] T001 Hiến pháp nguyên tắc VII lên 4.4.0 (chủ xưởng duyệt 2026-12-25)
- [X] T002 `tools/fframes/src/main.rs`: bộ mã hoá `png` cho clip
- [X] T003 `tools/remotion/svg/entry.tsx`: `--frames`, `--id` cho Board, Design, Cam, CamEdge
- [X] T004 Đo lại R1 với PNG (cổng: ≥ 5 lần, SC-002)

## Phase 2: US1 (P1) Design, Animatic, Actions, Board
- [X] T005 [US1] `tools/remotion/ffpath.py`: `stills()`, `_cut()`, `where()`; khoá của gói Node gồm hash `svg/`
- [X] T006 [US1] `tools/remotion/engine.py`: `_run_ff` nhận mọi ảnh và video của mọi composition
- [X] T007 [US1] `cli.py`, `strip.py`, `filmcheck/design.py` hỏi `engine.browser(doc)`
- [X] T008 [US1] `tests/remotion/test_ffstills.py`, `fffake.py`

## Phase 3: US2 (P1) Camera
- [X] T009 [US2] `tools/remotion/svg/tosvg.mjs`: ô đặt theo pixel, dòng chữ; `test_ffsvg.py`
- [X] T010 [US2] `--camdata` và `ffpath.camdata`; so với Chrome trên hai phim 3D (SC-004)

## Phase 4: US3 (P2) Chờ khoá
- [X] T011 [US3] `tools/fframes/ff.py`: `lock(wait, say)`, khoá dùng chung với tiến trình con; test

## Phase 5: Kết
- [X] T012 Tài liệu (FR-010): `CLAUDE.md`, `tools/**/CLAUDE.md`, `docs/guide/06`
- [X] T013 Chạy thật mọi bước khi chặn Chrome (SC-003), hai phim cùng lúc (SC-005)
- [X] T014 Mọi bộ test (SC-006): ba bài `ui`, `online` trượt vì thời gian khi máy tải nặng, chạy riêng đạt
- [ ] T015 Sau khi merge, khi không có phim đang vẽ: `fframes build` ở cây chính, khởi động lại app của xưởng
