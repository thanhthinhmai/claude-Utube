# Tasks: 092 Nhân vật phẳng và chuyển động tay

## Phase 1: Mốc
- [x] T001 Ghi mã SVG mọi khung của "Bánh cô Ba" và `template-stage` trước khi sửa (scratchpad), kèm thời gian vẽ mỗi khung

## Phase 2: US1 Clip thử (P1)
- [x] T002 [US1] `film.kit_files` bỏ `kit/stage2/`, `stageshots.kit_key` theo phim, `stagebuild.mjs` chọn thư mục và chặn trộn kiểu; mốc `kit_hash`, `stage_sheets` không đổi
- [x] T003 [US1] `tools/remotion/kit/stage2/hand.ts`: đốt ngón, `turn`, đổi dáng theo từng ngón, đủ tên dáng cũ
- [x] T004 [US1] `tools/remotion/kit/stage2/arm.ts`: hai ống, bo tay áo, nếp khuỷu
- [x] T005 [US1] `tools/remotion/kit/stage2/head.ts`, `people.ts`, `figure.ts`: đầu, tóc, áo, dáng người, `follow`
- [x] T006 [US1] `tools/remotion/kit/stage2/index.tsx`, `acts.ts`, `scene.ts` (dáng tay số qua các khung, thân theo tay, tay nghỉ theo người)
- [x] T007 [US1] `tests/remotion/test_stage2.py`: SC-002, SC-003 trên chính các khung của clip thử, không giật khi đổi mặt, đủ dáng, mốc phim cũ
- [x] T008 [US1] Bảng dáng tay, dải khung nắm→mở và bảng Nam, Khải; so cạnh mẫu, sửa đến khi khớp
- [x] T009 [US1] `films/thu-tay/`: sảnh (ảnh tĩnh cạnh mẫu đạt trước), hai người, cảnh lau sàn, đổ cà phê, chỉ tay
- [x] T010 [US1] Dựng trên GPU, soi từng khung, SC-004 bằng agent ngoài, ghép cạnh mẫu
- [x] T011 [US1] Gửi chủ xưởng. **Cửa: dừng chờ "đạt"** (đạt 2027-01-01, sau vòng 3)

## Phase 3: US2 Mọi phim mới (P2, sau T011)
- [x] T012 [US2] `film.py`, `stageshots.py`: bảng nhân vật và `_USES_STAGE` theo `stage2`; test phim cũ và cảnh báo khi đổi kiểu
- [x] T013 [US2] Phép soi `fingers` trong `stagecheck.py`, thêm cảnh sai và cảnh đúng vào `stagefaults.py`
- [x] T014 [US2] `stage2/sheets.tsx`, `designsuggest.py`, `template-stage/` dùng kiểu mới
- [x] T015 [US2] Đủ dáng người, tóc, áo, phụ kiện cho phim nhiều người; ghế ngồi, trẻ em, quay lưng
- [x] T016 [US2] `tools/remotion/CLAUDE.md`, `CLAUDE.md`, skill `film-make`, `docs/guide/06-video-remotion.md`

## Phase 4: US3 Phim đang dừng (P3)
- [ ] T017 [US3] Đưa bản mới vào app (hỏi chủ xưởng), chạy tiếp phim từ Design

## Phase 5: Chốt
- [x] T018 Chạy các bộ test liên quan, đo thời gian vẽ (SC-006), converge, PR
