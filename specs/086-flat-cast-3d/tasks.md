# Tasks: Phim nhân vật phẳng trong bối cảnh 3D, ngang kênh mẫu

**Input**: [spec.md](spec.md) · [plan.md](plan.md) · [research.md](research.md) · [stage.md](contracts/stage.md)
**Quy ước**: phần A làm ở `references/round-head-3d/` (ngoài git). Phần B viết code ở worktree riêng của nhánh. Không commit, gộp hay phát hành khi chủ xưởng chưa bảo. `[P]`: làm song song được.

# Phần A: chứng minh chất lượng (ngoài xưởng)

## Phase 1: Học mẫu và ba điểm khó
- [x] T001 [P] [US5] Xem trọn `v01`, `v02`, `v03` (mỗi video một agent Opus, kèm lời thoại): mở đầu, chuỗi biến cố, câu đùa, đối thoại, đoạn kết, kèm mốc giây; ghi `references/round-head-3d/analysis/story-full.md` (FR-010)
- [x] T002 [P] [US3] Đo cách mẫu dàn cảnh: tiền cảnh, qua vai, đi sâu, số lớp, số nơi mỗi phút, số đồ mỗi nơi; ghi `analysis/staging-full.md`
- [x] T003 [US1] Cái ôm bằng nhóm chạm nhau: lại gần → ôm → buông, máy động, tay cầm cốc; soi khung trước và sau lúc nhập/tách
- [x] T004 [US3] Máy đi sâu và góc qua vai; đo góc lệch tối đa của tấm
- [x] T005 [US4] Đầu xoay trước → ba phần tư → nghiêng → sau; khăn áo rũ khi đứng yên
- [x] T006 **Cổng 1**: đặt T003–T005 cạnh khung mẫu, ghi số vào `research.md` R7. Không đạt thì dừng và báo

## Phase 2: Đoạn thử 20–30 giây
- [x] T007 [US5] Kịch bản mới theo T001: thoại hai người, 4–5 nơi, câu chốt nhìn là hiểu; một agent chấm trước khi dựng
- [X] T008 Dựng bằng bản thử, giọng miễn phí; soi mọi khung quanh chỗ cắt
- [x] T009 (chấm mù đạt ở vòng 2 và 3; 2026-12-26 chủ xưởng nhận v3 kèm câu hỏi duyệt spec, plan, hiến pháp VII và trả lời "Ok thế mày xử lý tiếp cho tao", chưa nhận xét riêng về tiếng) **Cổng 2**: ba lượt chấm mù (research R6), tối đa 3 vòng (SC-001); gửi chủ xưởng xem có tiếng (SC-002). **Không đạt thì không sang phần B**

# Phần B: xây vào xưởng (chỉ sau khi chủ xưởng nói đạt ở T009)

## Phase 3: Nền móng
- [X] T010 Sửa hiến pháp 4.6.0 mục VII trong `.specify/memory/constitution.md` (chỉ khi chủ xưởng đồng ý quyết định A)
- [X] T011 Khoá mã theo dõi của phim cũ và phim có nền 085 trong `tests/remotion/test_stage_old.py`; `film.kit_files` chỉ tính `kit/stage/` cho phim dùng nó (FR-014)
- [X] T012 `tools/remotion/kit/stage/scene.ts`: kiểu dữ liệu, đồng hồ, phép chiếu mét ↔ tấm; test điểm mốc lệch ≤ 2 px
- [X] T013 `kit/stage/cast.tsx`, `face.tsx`: dàn nhân vật, lớp có tên, bốn hướng nhìn (FR-008, FR-013)
- [X] T014 `tools/remotion/svg/stage.tsx`: xuất `scene.json` và SVG từng lớp cho mỗi khung
- [X] T015 `tools/fframes/ff.py`: vẽ lớp trong suốt, không sửa `main.rs`; test với `studio-ff` giả
- [X] T016 `tools/blender/sets/stage.py`: tấm, bóng, vết chân, đèn riêng, màu đèn lên nhân vật, đồ cử động (FR-001); không làm cũ góc máy 085
- [X] T017 `tools/remotion/stageshots.py` và `cli.py`: lệnh `remotion stage`, khoá cảnh, chạy tiếp, một lượt GPU một lúc, xoá tệp tạm, kiểm hai ổ, mã 3 khi không GPU hoặc ở trong việc của app (FR-015)

## Phase 4: US1 - Tay và lớp (P1)
- [X] T018 [US1] `kit/stage/arms.ts`: chỗ cầm, tay hai khúc, lỗi `reach`; test 200 dáng (FR-002)
- [X] T019 [US1] `kit/stage/group.tsx`: nhóm chạm nhau theo luật trong contracts, đưa đồ (FR-003)
- [X] T020 [US1] `tools/remotion/stagecheck.py`: `hand_off`, `reach`, `floating`, `sink`, `card_cut`, `order`

## Phase 5: US3, US4 - Máy quay và diễn xuất
- [X] T021 [P] [US3] Bộ máy quay trong `scene.ts`; `edge_on`, `face_cut`, `face_hidden` (FR-006)
- [X] T022 [P] [US3] `tools/remotion/stagegrammar.py`: đo so với danh sách cảnh đã gán nhãn của mẫu (FR-007)
- [X] T023 [US4] `kit/stage/acts.ts`: bộ động tác của FR-008; `pop`, `slide`, `stiff`
- [X] T024 [US4] Thoại nhiều người, người nghe phản ứng; `speaker` (FR-009)

## Phase 6: US2 - Sổ cảnh (P1)
- [X] T025 [US2] `tools/remotion/stageledger.py`: trạng thái đầu/cuối tự lấy, đồ giữ trạng thái qua cảnh, đọc `ledger.json` (FR-004)
- [X] T026 [US2] Các phép `cut_*`; `cut_180`, `cut_jump` dùng lại hình học của `tools/filmcheck/blocking.py`
- [X] T027 [US2] Miễn theo cảnh, chỉ chủ xưởng: `tiers.EXCEPTABLE` và danh sách luật chỉ chủ xưởng (FR-005)
- [ ] T028 [US2] `tests/remotion/stage_faults.json` và bộ thử 18 lỗi: mỗi lỗi một cảnh sai, một cảnh đúng (SC-004); dựng 18 cảnh đúng, agent ngoài xem (SC-003)

## Phase 7: US6 - Đủ để làm phim
- [X] T029 [US6] `plates.py`, `film.py`, `kit/plate.tsx`, `tiers.py`: khoá cảnh theo plan; test nháp → đủ khung giữ duyệt; sửa cảnh mà chưa dựng lại thì `render`, `fix`, `board`, `part` dừng
- [X] T030 [US6] Animatic, Board, Video theo phần, Actions; Design từ `cast.ts`; Camera đọc `cam` trong `scene.json` (FR-011)
- [X] T031 [US6] Test sửa một cảnh: `framemd5` các cảnh khác giữ nguyên, giữ một bản trước (FR-012)

## Phase 8: Phim nghiệm thu
- [X] T032 [US5] Bảng chấm kịch bản và bảng soi mắt (3 lỗi máy không bắt) vào skill `film-make`
- [X] T033 Kịch bản 75–90 giây, khoảng 10 nơi hoặc góc riêng, thoại hai người; agent chấm trước khi dựng
- [X] T034 Bối cảnh: mỗi nơi một script, xem cạnh khung mẫu
- [X] T035 Cảnh theo từng nơi, `--check`, nháp, soi
- [X] T036 Âm thanh, giọng miễn phí; dựng đủ khung; đo SC-005, SC-006
- [ ] T037 **Cổng 3**: ba lượt chấm mù, tối đa 3 vòng (SC-001); chủ xưởng xem có tiếng (SC-002). Muốn thu ElevenLabs thì hỏi riêng số credit

## Phase 9: Hoàn thiện
- [X] T038 [US6] `film pull`, `film push --code` mang theo `episode/stage/`; `templates.save` từ chối
- [X] T039 [P] [US6] `soundsuggest.py` đọc `events` của cảnh
- [X] T040 [P] `CLAUDE.md`, `tools/{remotion,blender}/CLAUDE.md`, skill `film-make`, `docs/guide/` (FR-016)
- [X] T041 Mọi bộ test; đối chiếu mã theo dõi của phim thật trên máy (SC-007). 2026-12-28: 28 phim nạp được cho mã giống main; 4 phim không nạp được ở cả hai bản

## Phụ thuộc
T001, T002, T003–T005 làm ngay, song song phần không dùng GPU. T006 chặn Phase 2. **T009 chặn toàn bộ phần B.** Phase 3 chặn 4–6; Phase 6 sau 4 và 5 (bộ thử cần đủ phép kiểm); Phase 7 chặn 8.
