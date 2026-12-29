# Tasks: Vẽ nhanh hơn cho phim người phẳng trong bối cảnh 3D (đợt 1)

**Input**: `specs/089-stage-faster/` (plan, spec, research, data-model, contracts) · Test có trong từng câu chuyện (CLAUDE.md đòi chạy test).

## Phase 1: Nền chung

- [x] T001 Thêm `samples(doc)` ("16 | 32; vắng = 32") và truyền số mẫu vào `quality` ở `tools/remotion/stageshots.py`; `look_key` không đổi khi 32
- [x] T002 Nhận `samples` (16 | 32) trong yêu cầu vẽ của app ở `tools/blender/draws.py`, `tools/blender/drawrun.py`, `tools/blender/drawclient.py`

## Phase 2: US1 Vẽ nhanh hơn (P1) — MVP

**Kiểm độc lập**: vẽ lại bản sao "Bánh cô Ba", đọc `out/stage/timing.json`.

- [x] T003 [US1] Script `tools/blender/sets/lane.py`: chờ `scenes/<shot>/READY`, ghi nhịp chờ, bỏ cuộc sau hạn, dừng khi có `STOP`
- [x] T004 [US1] Vẽ gối nhau trong `draw_set`/`_draw_turn` của `tools/remotion/stageshots.py`, dùng chung cho chat và `tools/blender/drawrun.py`; tuần tự khi thiếu RAM hoặc chạy lại sau lỗi
- [x] T005 [US1] Ghi thời gian từng phần vào `out/stage/timing.json`, dòng tổng kết, `times.json` của lượt vẽ app
- [x] T006 [P] [US1] `samples: 16`, 25 fps cho phim mẫu ở `tools/remotion/template-stage/`
- [x] T007 [US1] Bài kiểm ở `tests/remotion/test_stageshots.py`, `tests/online/test_draw_api.py`, `tests/blender/`

## Phase 3: US2 Soi bối cảnh (P1)

**Kiểm độc lập**: bộ lỗi cố ý bị bắt, 9 bối cảnh thật không bị chặn.

- [x] T008 [US2] Script Blender `tools/blender/sets/probe.py` (ảnh nhỏ + bản đồ trời bằng tia)
- [x] T009 [US2] `tools/remotion/setprobe.py`: chọn góc máy, khoá, luật, bộ nhớ, miễn; loại yêu cầu `probe` ở `tools/blender/draws.py`, `drawrun.py`, `drawclient.py`
- [x] T010 [US2] Nối vào `stageshots.make` và cờ `--probe` ở `tools/remotion/cli.py`; `qc except` nhận tên bối cảnh ở `tools/filmcheck/`
- [x] T011 [US2] Hiệu chỉnh ngưỡng trên bối cảnh thật và lỗi cố ý; bài kiểm `tests/remotion/test_setprobe.py`

## Phase 4: US3 Duyệt phần đầu trước (P2)

**Kiểm độc lập**: xin vẽ đủ khung phần 2 khi phần 1 chưa duyệt thì bị từ chối.

- [x] T012 [US3] Luật chờ phần đầu trong `tools/remotion/stageshots.py` (nháp không bị chặn; phim ≤ 90 giây hoặc một phần không bị chặn)
- [x] T013 [US3] Thời gian vẽ thật và ước tính ở `tools/filmcheck/partvideo.py`; bài kiểm `tests/remotion/test_partvideo.py`

## Phase 5: US4 Design không chờ cảnh (P2)

- [x] T014 [US4] `plates.check` chỉ xét nền mà bảng Design gọi tới ở `tools/remotion/plates.py`; `tools/filmcheck/design.py` bỏ riêng bảng dùng cảnh chưa vẽ; bài kiểm `tests/remotion/test_plates.py`, `test_design.py`

## Phase 6: US5 Giới hạn lượt chạy theo phim (P2)

- [x] T015 [US5] `run_limit` theo độ dài phim ở `tools/runner/worker.py`; bài kiểm `tests/online/test_stage_app.py`

## Phase 7: Hoàn thiện

- [x] T016 [P] Tài liệu: `docs/guide/06-video-remotion.md`, `.claude/skills/film-make/SKILL.md`, `tools/remotion/CLAUDE.md`, `CLAUDE.md`, lời dặn của việc app
- [x] T017 Chạy mọi bộ test song song
- [x] T018 Nghiệm thu trên bản sao "Bánh cô Ba" theo `quickstart.md`, gửi video cạnh nhau cho chủ xưởng

## Phụ thuộc

T001 → T002, T004 · T003 → T004 → T005 · T008 → T009 → T010 → T011 · T012 → T013 · US4 và US5 độc lập · T017, T018 sau cùng. Làm US1 trước, đo, rồi US2.
