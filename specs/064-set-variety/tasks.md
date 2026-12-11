# Tasks: Luật đa dạng bối cảnh cho phim What If dài

## Phase 1: US3 nền: đo và ngưỡng mặc định
- [x] T001 [US3] `tools/style-learn/sl/variety.py`: `learn(set, window)`, `lines()`, `thresholds()`, `write()`
- [x] T002 [US3] `learn variety` trong `tools/style-learn/learn.py` (`--window`, `--write`)
- [x] T003 [US3] Chạy trên `whatif-long`, ghi `tools/remotion/variety.json`; đối chiếu SC-002
- [x] T004 [US3] `tests/learn/test_variety.py` (bộ giả: số đo theo cửa sổ, bỏ video thiếu nhãn, < 3 video thì lỗi, `--write`)

## Phase 2: US1 `qc plan` (P1)
- [x] T005 [US1] `rmfilm.shots()`: đọc `set`/`design` từ `episode.json → shots`
- [x] T006 [US1] `tools/filmcheck/variety.py`: `thresholds`, `windows`, `rules`
- [x] T007 [US1] `plancheck.run` gọi `variety.rules` cho phim What If dài; `tiers` thêm `VARIETY_RULES` (chỉ người dùng được miễn)
- [x] T008 [US1] `tests/filmcheck/test_variety.py`: từng lỗi, miễn theo shot, phim ngắn bỏ qua, cửa sổ cuối gộp, thiếu `set`/`design`
- [x] T009 [US1] Ghi `design` cho các shot của phone-battery, chạy `qc plan` (SC-001)

## Phase 3: US2 mốc của kịch bản (P2)
- [x] T010 [US2] `variety.anchors()` cùng cảnh báo trong `script.check` cho phim What If dài
- [x] T011 [US2] Test mốc: thiếu mốc, dải không mốc, mốc không có trong lời, không đoạn nào có `at`

## Phase 4: Tài liệu và kiểm
- [x] T012 skill `film-make`, `tools/remotion/CLAUDE.md`
- [x] T013 Chạy 5 bộ test (`tests/run.sh`, `tests/learn/run.sh`, `tests/remotion/run.sh`, `tests/filmcheck/run.sh`, `tests/render/run.sh`); commit đúng tệp, PR
