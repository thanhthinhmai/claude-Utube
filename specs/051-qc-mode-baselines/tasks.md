# Tasks: qc shots tăng dần giữ số đo gốc theo từng chế độ vẽ

**Input**: `specs/051-qc-mode-baselines/` (spec.md, plan.md, research.md, data-model.md, quickstart.md)

Mức Nhẹ: một story (US1). Spec đòi kiểm tăng dần so với `--full` (FR-005, SC-001), nên có test.

## Phase 1: User Story 1 - Lượt qc ở chế độ khác không làm mất số đo gốc (P1)

**Goal**: mỗi chế độ (video, still) có số đo gốc riêng; khung chỉ dùng lại khi ảnh trên đĩa đúng là ảnh đã đo.

**Independent Test**: chuỗi qc (video) → sửa shot → qc (still) → fix → qc (video) trên phim giả: lượt cuối chỉ vẽ shot đổi cùng shot kề bên, lỗi giống `--full`.

### Tests

- [X] T001 [US1] Thêm vào `tests/remotion/test_qc_incremental.py` bài `test_other_mode_keeps_the_baseline`. Giả `rmfilm.state` cho chế độ `video` hoặc `still`, và `rmfilm.frames` trả `mode` theo đó (`video` hoặc `gpu`). Chuỗi: qc video → sửa S5 → qc still (lần đầu, đo cả 8) → về video → qc chỉ vẽ S4, S5, S6, có `incremental`, lỗi giống `--full`. Sau đó sửa S2 → qc still chỉ vẽ S1, S2, S3 (acceptance 2). Kiểm `frames-video.json` và `frames-still.json` cùng còn (acceptance 3, FR-003).
- [X] T002 [US1] Thêm vào `tests/remotion/test_qc_incremental.py` bài `test_changed_image_is_measured_again` (FR-007): sau một lượt qc, ghi đè ảnh `.check/shots/S3.jpg` bằng ảnh khác. Lượt sau chỉ vẽ S2, S3, S4.
- [X] T003 [US1] Thêm vào `tests/remotion/test_qc_incremental.py` bài `test_old_single_file_is_read` (FR-006): đổi tên `frames-<mode>.json` thành `frames.json` và bỏ `sha`, rồi sửa một shot. qc chỉ vẽ shot đổi cùng shot kề bên. Sau lượt đó `frames.json` không còn, chỉ còn tệp theo chế độ.
- [X] T004 [US1] Sửa `test_words_or_mode_change_measures_all` để đọc và ghi `frames-still.json` thay cho `frames.json` (chế độ vẽ của phim giả là `gpu`, thuộc `still`).

### Implementation

- [X] T005 [US1] Trong `tools/filmcheck/shotcheck.py`, thêm `_mode_kind(mode)` (`"video"` → `"video"`, còn lại → `"still"`) , `_sha_img(d, file)` và `_read_baseline(out, kind)` (đọc `frames-<kind>.json`, rồi `frames.json` cũ).
- [X] T006 [US1] Trong `tools/filmcheck/shotcheck.py`, sửa `_incremental`:
  - đọc `frames-<st.mode>.json`; nếu không có thì đọc `frames.json` cũ khi `_mode_kind(old.mode) == st.mode` (R3);
  - thêm vào tập đổi mọi shot có khung (`frames` hoặc `motion`) mang `sha` mà ảnh trên đĩa thiếu hoặc có `sha` khác (R2, "khung không có `sha` thì được tin");
  - giữ nguyên các điều kiện khác của 050.
- [X] T007 [US1] Trong `tools/filmcheck/shotcheck.py`, sửa chỗ ghi số đo gốc ở `run()`:
  - chỉ ghi khi `_mode_kind(got.mode) == inc.mode`;
  - mỗi khung `frames` và `motion` có thêm `sha` = 16 hex đầu SHA-256 của ảnh;
  - ghi `frames-<kind>.json`, rồi xoá `frames.json` cũ nếu còn.
- [X] T008 [US1] Trong `tools/remotion/CLAUDE.md`, thêm một dòng ở phần qc shots tăng dần: số đo gốc riêng cho từng chế độ (`frames-video.json`, `frames-still.json`), khung chỉ dùng lại khi ảnh còn đúng.

## Phase 2: Polish

- [X] T009 Chạy `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh`, `sh tests/ui/run.sh`, `sh tests/render/run.sh`.
- [X] T010 Đo thật SC-002 theo `quickstart.md` trên `whatif-ngu-ho`, ghi số vào `quickstart.md`, rồi đưa phim về đúng code đã giao.

## Dependencies

T001–T004 viết trước (sẽ đỏ) → T005 → T006 → T007 → T008 → T009 → T010. Mọi task sửa cùng hai tệp nên làm tuần tự, không có [P].

## Implementation Strategy

MVP là toàn bộ US1 (T001–T008). Sau đó chạy test (T009) và đo thật (T010).

## Phase 3: Bổ sung sau đo thật

- [X] T011 [US1] `tools/filmcheck/shotcheck.py`: bản sao ảnh theo chế độ `.check/shots/.mode-<kind>/` (`_mode_copy`, `_restore`). Khi ảnh chung bị chế độ kia vẽ đè thì đặt lại từ bản sao (research R2 bổ sung). Test: phim giả vẽ lệch màu theo chế độ; `test_changed_image_is_measured_again` kiểm cả đặt lại và đo lại.
- [X] T012 [US1] `tools/filmcheck/shotcheck.py`: `label_base` không có chế độ cho `labels.json` (FR-008, R4). Test: lượt still sau lượt video chỉ gán nhãn S5.
