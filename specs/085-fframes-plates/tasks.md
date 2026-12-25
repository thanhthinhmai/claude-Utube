# Tasks: Nền Blender cho phim Remotion vẽ bằng fframes

**Input**: [spec.md](spec.md) · [plan.md](plan.md) · [research.md](research.md) · [plates.md](contracts/plates.md)
**Quy ước**: mọi code viết ở worktree `/home/thinhmt/claude-Utube-085` với thư mục Windows riêng. Không commit, gộp hay phát hành khi chủ xưởng chưa bảo. `[P]`: làm song song được.

## Phase 1: Chuẩn bị
- [x] T001 Tạo worktree riêng từ `main`, chép `specs/085-fframes-plates/` sang; đặt `.studio/fframes.json` của worktree trỏ vào thư mục Windows riêng (`fframes config --win-dir`)
- [x] T002 Test khoá mã băm phim không nền bằng phim giả trong lớp `OldFilms` của `tests/remotion/test_plates.py` (`kit_hash`, `reuse_key`, `segments_key`, `shot_hashes`, băm Design); ghi mã của các phim thật trên máy và của shot Blender phim AE vào tệp ngoài git để so ở T032
- [x] T028 Sửa hiến pháp 4.5.0 mục VII trong `.specify/memory/constitution.md` (chủ xưởng đồng ý 2026-12-25); làm trước T003

## Phase 2: Nền móng, có cổng bộ nhớ (chặn mọi phase sau)
- [x] T003 `images` theo từng clip trong `tools/fframes/src/main.rs`: nạp trước clip, thả sau clip, lỗi ảnh là mã 2 kèm tên ảnh
- [x] T004 [P] Giữ trường `image` trong `FFError` và nhận `images` ở `tools/fframes/ff.py`, `tests/remotion/fffake.py`
- [x] T005 Build vào thư mục Windows riêng; đo SC-004 (1 500 ảnh khác nhau; 6 đoạn theo khung có shot 12 giây; bộ nhớ trả lại giữa các clip); ghi số và chốt trần vào `specs/085-fframes-plates/research.md`. **Cổng: không đạt thì dừng, báo chủ xưởng**

## Phase 3: US1 - Phim dùng ảnh nền vẽ được ở mọi bước (P1)
**Test độc lập**: phim thử có nền tĩnh, nền theo khung, shot không nền, shot bắt đầu giữa chừng, shot chiếu ngược; Board và video đủ nền.
- [x] T006 [P] [US1] Test của `plates.py` và mười lỗi ảnh trên cả hai đường vẽ trong `tests/remotion/test_plates.py`
- [x] T007 [US1] `tools/remotion/plates.py`: đọc `episode/plates.ts`, đổi href ra tệp, kiểm tệp (có, mở được, cỡ, sha, đủ khung, trong phim, không liên kết ra ngoài), từ chối `withCam`, tính dung lượng giải nén
- [x] T008 [US1] `tools/remotion/kit/plate.tsx`: `<Plate>`, `at()`, đồng hồ `t`, lỗi ngoài khoảng và sau lưng máy, chờ ảnh ở đường Remotion
- [x] T009 [US1] `tools/remotion/film.py`: chỉ tính `plate.tsx` khi phim nhập nó; tên trong `plates.ts` ra khỏi danh sách tên dùng chung; T002 vẫn đạt
- [x] T010 [US1] `tools/remotion/svg/entry.tsx`, `svg/tosvg.mjs`: trả về `href` từng khung; lỗi nêu đúng khung, kể cả trong worker
- [x] T011 [US1] `tools/remotion/ffpath.py`: so `href` với góc máy shot thấy được, chép ảnh sang Windows, `images` cho mỗi clip, clip con khi vượt trần rồi nối không mã hoá lại (video và ảnh tĩnh)
- [x] T012 [US1] Gọi phép kiểm trước khi rẽ đường vẽ trong `tools/remotion/engine.py` và trong `ffcompare.py`; `ffcompare.py` hiện SSIM đã làm mờ
- [ ] T013 [US1] Thử thật bằng ảnh có sẵn của demo: Design, Animatic, Camera, Actions, Board, ảnh kiểm, video; `ffcompare` 20 khung (SC-002), xem khung kém nhất. **Xong trừ `ffcompare` (SC-002): Chrome mất GPU từ lúc máy khởi động, chờ `wsl --shutdown`; lỗi đồng hồ của `<Plate>` có bài thử Node thật ở `tests/remotion/test_plates_node.py`**

## Phase 4: US2 - Dựng bối cảnh Blender ngay trong phim (P1)
**Test độc lập**: dựng 14 góc máy của demo, đổi một góc, chạy lại chỉ dựng góc đó.
- [x] T014 [P] [US2] Test khoá dựng, trạng thái, độ dài theo đồng hồ, trùng tên, đúng ví dụ contracts trong `tests/blender/test_views.py`
- [x] T015 [US2] `tools/blender/views.py`: chạy `views()` ngoài Blender, khoá từng góc, độ dài từ `timeline.json`, cảnh báo số liệu ngoài `views()`, gọi Blender
- [x] T016 [US2] `tools/blender/sets/diorama.py`: chuyển kit của demo (`base.py`): vật liệu, khối, đèn, trời, `math`, `rng`, `exposure`, chỉnh màu
- [x] T017 [US2] `tools/blender/sets/entry.py`: kiểm Cycles có GPU, dựng một lần cho mọi góc, `move`, `ease`, `focus`, `fstop`, xuất số liệu máy
- [x] T018 [US2] Lệnh `remotion plates` trong `tools/remotion/cli.py` và ghi `plates.ts`, `public/plates/index.json` (nguyên tử, mã 0/1/2/3, từ chối trong việc của app, báo trước lần đầu thêm nền)
- [x] T019 [US2] Phép đo chỗ đứng SC-008: cảnh có mốc, so tâm mốc với `at()`, tĩnh và theo khung, `over` 1,0 và 1,15, trong `tests/blender/test_projection.py` (bỏ qua khi máy không có Blender)
- [x] T020 [US2] Dựng 14 góc máy của demo bằng lệnh mới, đặt cạnh ảnh demo

## Phase 5: US3 - Sửa một chỗ chỉ dựng lại phần đó (P2)
**Test độc lập**: thay ảnh dùng ở vài shot, sửa, `framemd5` ngoài đoạn không đổi.
- [x] T021 [P] [US3] Test trong `tests/remotion/test_plates_fix.py`: đổi, thêm, bỏ góc máy; đổi tĩnh thành theo khung; đúng bước mất duyệt
- [x] T022 [US3] `tools/remotion/fixer.py`: mép đoạn không phải khung khoá thì dùng đầu shot đang là khung khoá; `parts()` giữ nguyên
- [x] T023 [US3] Chạy thật `fix` trên video dựng liền và video `--from-parts`; so `framemd5` (SC-003)

## Phase 6: Đưa phim sang app (US2.6, FR-011, FR-012)
- [x] T024 Test trong `tests/remotion/test_appsync.py`: mang `blender/` và nền, `push --code` khi chưa có video, từ chối khi app có sửa chưa kéo về, xoá nền không còn dùng
- [x] T025 `tools/filmcheck/appsync.py`, `cli.py`: `film push --code`, `blender/`, in số tệp và dung lượng
- [x] T026 [P] `tools/remotion/templates.py`: từ chối lưu mẫu từ phim có nền, kèm test trong `tests/remotion/test_templates.py`

## Phase 7: Hoàn thiện
- [x] T027 Ba shot thật từ Design đến video (SC-001): nền theo khung, đồng hồ khác 0 hoặc ngược, trong nhà; một shot qua một bản sao kho app thử, không đụng app đang chạy
- [x] T029 [P] Tài liệu: `CLAUDE.md`, `tools/CLAUDE.md`, `tools/fframes/CLAUDE.md`, `tools/remotion/CLAUDE.md`, `docs/guide/`, `.claude/skills/film-make/SKILL.md`
- [x] T030 Chạy các bộ test: `tests/run.sh`, `tests/remotion`, `tests/blender`, `tests/ae`, `tests/ui`, `tests/online`, `tests/filmcheck`, `tests/render`
- [x] T031 Đối chiếu từng tiêu chí SC-001–008, ghi kết quả vào `specs/085-fframes-plates/HANDOFF.md`
- [x] T032 So mã băm phim thật với bản ghi ở T002 (SC-006); so thời gian vẽ một đoạn của phim không nền trước và sau (FR-010)

## Thứ tự
T001 → T002, T028 → T003–T005 (cổng) → US1 → US2 → US3 → Phase 6 → Phase 7. US2 dùng `plates.py` của US1; T014, T016 làm trước được. US3 cần US1.

**Bản dùng được sớm nhất**: hết US1 và US2, vì thiếu lệnh dựng nền thì phim không có ảnh hợp lệ để dùng.
