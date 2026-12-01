---
description: "Tasks for 045: phương pháp What If cho phim After Effects và Blender"
---

# Tasks: Phương pháp What If cho phim After Effects và Blender

**Input**: specs/045-whatif-method-ae/ (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: có. Xưởng luôn chạy các bộ test (tests/run.sh, filmcheck, ae, ui, learn). Mỗi phần có bài thử cạnh mã.

**Organization**: theo user story. Thứ tự làm: US1 (P1) → US4 (P2, đo trước) → US2 (P2) → US3 (P3) → US5 (P3).

## Phase 1: Setup

- [X] T001 Sửa upstream của nhánh 045 (đang theo origin/main) bằng `git branch --unset-upstream` trong /home/thinhmt/claude-Utube-045, rồi chạy 5 bộ test gốc để ghi mốc (tests/run.sh, tests/filmcheck/run.sh, tests/ae/run.sh, tests/ui/run.sh, tests/learn/run.sh)
- [X] T002 [P] Tạo bản ghi khoá AE của một phim mẫu không dùng phần mới (khoá CAM sinh ra bởi CU.planCam) làm đối chứng SC-008 trong tests/ae/fixtures/legacy_cam_keys.json

---

## Phase 2: Foundational

- [X] T003 Thêm điểm `"board"` sau `"camera"` trong `POINTS`, `STEP`, `AE_ONLY`; `AE_ON` có `"board"` chỉ cho phim mới (R13: `points.json` vắng hoặc `film.json.created` ≥ ngày phát hành); thêm `points.require(d, point)` trả lỗi mã 2 trong tools/filmcheck/points.py (đổi theo R13 mới: bật bằng `film.json` `"method": "whatif"`)
- [X] T004 Thêm `"board"` vào `reviews.POINT_KINDS` và `KINDS["board"] = "board review"`; tạo review board thì đóng lượt ghi chú cũ (như cast) trong tools/studio/studio/reviews.py
- [X] T005 Thêm `board_state(d)` và đặt Board giữa Camera và Voice trong `base_states`/`status`/`after`/`impact` trong tools/filmcheck/steps.py
- [X] T006 [P] Bài thử điểm board: phim mới bật, phim cũ giữ nguyên danh sách, thứ tự bước, `require` mã 2 trong tests/filmcheck/test_points_board.py (gộp vào tests/filmcheck/test_board.py, lớp Point)

**Checkpoint**: điểm Board tồn tại nhưng chưa có nội dung.

---

## Phase 3: User Story 1 — Board ảnh tĩnh tự soi (P1) 🎯 MVP

**Goal**: ảnh khung chính mọi shot, bản chấm 11 mục, ghi chú, duyệt; Voice và Animatic chờ Board.

**Independent Test**: quickstart §3: `board build` → `board check` → `voice make` thoát mã 2 → duyệt → `voice make` chạy.

### Tests
- [X] T007 [P] [US1] Bài thử trạng thái Board (`missing → unchecked → failing → clean → sent → approved`, fingerprint lệch thì mất duyệt), lịch sử `history.jsonl`, ghi chú qua pins với `base` (409) trong tests/filmcheck/test_board.py
- [X] T008 [P] [US1] Bài thử luật chấm: 6 mục `block` (`perspective`, `float_or_shadow`, `hands_face_hero`, `continuity`, `same_size_angle`, `our_character`), 5 mục `remind` (`read_1s`, `light_source`, `depth`, `enough_objects`, `little_text`); mục máy `same_size_angle` từ shot_plan hai shot liền kề; `little_text` đếm lớp chữ; `board send` từ chối khi còn block lỗi, shot chưa chấm, ảnh cũ trong tests/filmcheck/test_boardcheck.py (gộp vào tests/filmcheck/test_board.py, lớp Rules)
- [X] T009 [P] [US1] Bài thử API board (notes POST/DELETE, send tạo việc board-fix, approve chỉ chủ xưởng và 409 khi còn lỗi chặn) trong tests/ui/test_board_api.py

### Implementation
- [X] T010 [US1] Viết `boardcheck.py`: `ITEMS` (id, mức, máy đo hay không) đúng bảng data-model; `machine_checks(d, sid)`; `record(d, sid, item, ok, note, at)` với `CheckResult {ok, level: "block"|"remind", note, at: [x,y]|null (0–1), by: "claude"|"machine"}`; đọc tiêu đề bẫy `trap:<slug>` từ tools/ae/TRAPS.md làm mục remind, trong tools/filmcheck/boardcheck.py
- [X] T011 [US1] Viết `board.py`: `build(d, shots)` gọi camstills ở chế độ board (khung `at` = 0.4 × độ dài nếu không ghi, máy theo phương án đã chọn tại khung đó) → `board/S#.jpg` 960×540; `src_sha` (băm ae/S#.jsx | blender/S#.py, khối camera, cast) để chỉ dựng lại shot đổi; `load/save` `board/checks.json` `{version:1, shots, round, sent_at, approved}` ghi nguyên khối; `state(d)`; `fingerprint(d)`; `send(d)`; `approve(d, fp)`; notes qua tools/filmcheck/pins.py; AE chưa sẵn sàng → lỗi mã 3 "AE chưa sẵn sàng", Blender thiếu → shot đó `missing` với lý do "thiếu plate", không ảnh tạm, trong tools/filmcheck/board.py
- [X] T012 [US1] Thêm chế độ khung chính vào camstills (`CU.BOARD=1`, thời điểm `at` theo shot, kích thước 960×540, Blender `--still <khung> --half`), giữ nguyên hành vi cũ khi không gọi chế độ này, trong tools/filmcheck/camstills.py và tools/ae/kit/lib.jsx (làm bằng cách dùng lại STUDIO_AE_CAMSTILL=1 rồi cắt theo khung máy ở board.py, không sửa lib.jsx)
- [X] T013 [US1] Viết CLI `board build|check|status|send|note|reply|approve` đúng contracts/cli.md (mã thoát 0/1/2/3) trong tools/filmcheck/boardcli.py và định tuyến `board` trong bin/studio
- [X] T014 [US1] Chặn `voice make` và `ae draft` khi Board bật mà chưa duyệt (`Board chưa duyệt (sh bin/studio board status <film>)`, mã 2) trong tools/filmcheck/voicecheck.py (hoặc nơi `voice make` chạy) và tools/ae/draft.py
- [X] T015 [US1] Thêm `board_block(d)` vào trang phim và endpoint `/api/films/<id>/board/notes`, `notes/<nid>`, `notes/send`, `approve` theo contracts/api.md trong tools/studio/studio/filmsteps.py và tools/studio/studio/server.py (kiểm chủ phim qua gate.py) (ghi chú đi qua actions `board-note-add|remove`, duyệt qua `/reviews/{id}/decision` chung, không thêm endpoint riêng)
- [X] T016 [US1] Panel Board giữa Camera và Voice: lưới ảnh, huy hiệu chặn/nhắc, bản chấm có điểm lỗi vẽ trên ảnh, ghim ghi chú, "Send notes to Claude", "Approve" tắt khi còn lỗi chặn, trong tools/studio/studio/web/app.js
- [X] T017 [US1] Bước Board trong việc phim AE của runner (`board build` → Claude `board check` → sửa → `review board`; việc `board-fix` mang ghi chú) trong tools/runner/agent.py, tools/runner/worker.py và tools/runner/JOB.md
- [X] T018 [US1] Viết sổ bẫy ≥ 10 mục (`## <slug>: <tên>`, `Nhận ra:`, `Tránh:`, `Mục:`, `Nhóm:` hình|chuyển động|âm thanh, `Gặp lần đầu:` phim) từ traps.md What If (chỉ cách làm), charisma-30, continuity, lộ mép trong tools/ae/TRAPS.md
- [X] T019 [US1] Cập nhật luồng phim AE trong skill: thứ tự Script → Cast → Camera → Board → Voice → Animatic → Sound → render → tầng 4 → gói đăng; đọc TRAPS trước Board và trước chuyển động; cách Claude soi 11 mục; ghi thêm bẫy mới vào TRAPS.md sau mỗi phim, trong .claude/skills/film-make/SKILL.md

**Checkpoint**: US1 chạy độc lập (quickstart §3).

---

## Phase 4: User Story 4 — Cổng chuyển động bốn số (P2)

**Goal**: đo đúng cách người dùng; chặn ở Animatic và tầng 4 cho phim AE; tham khảo cho page/Remotion; số mẫu lưu trong phong cách.

**Independent Test**: quickstart §1 (draw-real 4.41 / 1.9 % / 3.17 / 2 trên 44, lệch ≤ 0.02) và §4.

### Tests
- [X] T020 [P] [US4] Bài thử thước đo trên video ffmpeg tổng hợp (khung đứng yên, khung đổi đều biết trước Δ), ngưỡng biên (mean 4.0 trượt, 4.01 đạt; still 2 % đạt, 2.1 % trượt; weak 5 % đạt, 5,3 % trượt; độ to là số thứ 5, chỉ đo trên master), bỏ khung cắt `d[a+1:b-1]`, shot < 0.5 s không tính là shot yếu (có ghi chú), `mean_nocut` tham khảo, thiếu venv thì mã 3; bài so draw-real chỉ chạy khi có /home/thinhmt/claude-Utube/films/whatif-draw-real, trong tests/filmcheck/test_motionmeter.py
- [X] T021 [P] [US4] Bài thử Animatic từ chối gửi duyệt khi motion trượt hoặc cũ hơn draft, cho qua khi có miễn `{shot:"*", rule:"motion"}` của chủ xưởng; tầng 4 chặn phim AE, không chặn page/remotion, trong tests/filmcheck/test_motion_gate.py (tests/filmcheck/test_motion_gate.py)

### Implementation
- [X] T022 [US4] Viết `motionmeter.py`: ffmpeg `scale=320:180,format=gray -r 30 rawvideo`, chạy phần numpy bằng tools/.venv/bin/python (như motioncheck.py); `THRESHOLDS = {mean_gt: 4.0, still_max: 0.02, shot_median_min: 3.0, weak_max: 0.05, still_px: 0.3, weak_px: 1.5}` ghi nguồn "luật người dùng 2026-12-01"; shot từ timing.json (AE), episode/timeline.json (Remotion), điểm cắt qc (page); kết quả MotionResult đúng data-model; `pass = mean > 4 ∧ still_pct ≤ 0.02 ∧ shot_median ≥ 3 ∧ weak_pct ≤ 0.05 ∧ (master) −15 ≤ LUFS ≤ −13 ∧ peak ≤ −1 dBTP`; shot < 0.5 s tính vào số phim nhưng không là shot yếu (ghi `short: true`); thêm `mean_nocut` (bỏ khung cắt) chỉ để tham khảo, trong tools/filmcheck/motionmeter.py
- [X] T023 [US4] Thêm `diagnose(d, shots)`: tách phần máy (từ khối camera) và phần trong khung, ra gợi ý theo nguyên nhân (máy đứng hoặc chậm, trong khung đứng yên N khung, giữ hình > 0.3 s), trong tools/filmcheck/motionmeter.py
- [X] T024 [US4] Lệnh `qc motion <film|video> [--shots] [--json]` (mã 2 khi trượt với phim AE; page/remotion luôn 0) và `animatic motion <film>` → animatic/motion.json có `source_sha` của draft, trong tools/filmcheck/qc.py, tools/filmcheck/animatic.py và bin/studio (`animatic motion` ở tools/filmcheck/cli.py; Animatic chặn qua animatic.problems)
- [X] T025 [US4] Chặn gửi duyệt Animatic khi motion trượt hoặc cũ, trừ khi có miễn `motion` của chủ xưởng (`tiers.add_exception` thêm luật `motion`, shot `*`, Claude không tự miễn), trong tools/filmcheck/animatic.py, tools/filmcheck/tiers.py và tools/studio/studio/reviews.py
- [X] T026 [US4] Luật motion ở tầng 4: đo master; chặn phim AE có điểm `board` bật (phim cũ bật bằng `points <film> on board`), phim AE cũ chưa bật và page/remotion chỉ tham khảo (Edge Case phim cũ), ghi `measures.motion`, trong tools/filmcheck/qc.py và tools/filmcheck/tiers.py (ghi `measures.motion_gate`, vì `measures.motion` đã là số đo của specs/023)
- [X] T027 [US4] `learn motion <bộ>` → references/<bộ>/profile/motion.json; `learn save` chép tóm tắt vào my-styles/<s>/motion.json (chỉ để so, không đổi ngưỡng), trong tools/style-learn/learn.py và tools/style-learn/sl/summary.py (`learn motion <bộ> --write <style>` thay cho chép ở `learn save`)
- [X] T028 [US4] App: `animatic.motion`, `motion_card`, endpoint `/api/films/<id>/motion/except` (chỉ chủ xưởng) trong tools/studio/studio/filmsteps.py và tools/studio/studio/server.py; cột Motion, dải bốn số, nút Waive, thẻ bốn số trang phim trong tools/studio/studio/web/app.js (miễn qua action `motion-waive|motion-unwaive` của điểm animatic, không thêm endpoint riêng)
- [X] T029 [US4] Đo SC-002 thật: chạy `qc motion` trên films/whatif-draw-real và whatif-snowed-in của cây chính, ghi kết quả vào specs/045-whatif-method-ae/quickstart.md (mục kết quả)

**Checkpoint**: cổng chạy; Board + cổng là MVP mở rộng.

---

## Phase 5: User Story 2 — Máy quay kiểu Remotion (P2)

**Goal**: run-in, follow, pull, lớp float và hits tất định; Blender đứng yên với plate dư mép.

**Independent Test**: quickstart §5: hai lần render trùng khung (PSNR inf), không lộ mép kể cả float.

### Tests
- [X] T030 [P] [US2] Bài thử khối camera mới (`camsuggest.validate`/plancheck): run-in tốc độ khung 0 ≥ 80 % trung bình; follow `path` ≥ 3 điểm, `t` tăng và trong shot, `lag` 0–0.5; `float.amp` 0–1.0 hoặc false; `hits[].cue` phải có trong sound/plan.json; `source: evidence` cần `evidence` không rỗng, trong tests/filmcheck/test_camblock_new.py
- [X] T031 [P] [US2] Bài thử AE kit: float bake tất định (hai lần cùng khoá, pha theo băm film+shot), overscan và camInside tính float+hits, khối cũ ra đúng tests/ae/fixtures/legacy_cam_keys.json, trong tests/ae/test_camlayers.py
- [X] T032 [P] [US2] Bài thử camlib đo `start_speed`, `follow`, `residual_drift` trên chuỗi khung tổng hợp trong tests/learn/test_camlib_runin.py

### Implementation
- [X] T033 [US2] (làm: `CU.camNew`/`CU.camPathFrames`/`CU.planCamNew` bake mỗi khung, lớp FLASH; không xoay — float chỉ dịch) `CU.planCam` đọc `move` run-in/follow/pull, `path`, `lag`; thêm `CU.camFloat(cam, amp, seed, frames)` (tổng 3 sin, góc ≤ 0.15°, bake mỗi khung), `CU.camHits` (rung `amp·e^(−t/decay)·sin(2π·18t)` bake; chớp lớp trắng 0.6→0 trong 4 khung), `CU.camInside` tính bao float+hits; `path[].t` co theo tỉ lệ độ dài mới khi thời lượng shot đổi; khối không có trường mới đi nhánh cũ, trong tools/ae/kit/lib.jsx
- [X] T034 [US2] Truyền thời điểm cue cho hits từ `soundplan.resolve()` theo timing.json vào dữ liệu dựng; cue dropped thì bỏ hit và báo, trong tools/ae/film.py và tools/filmcheck/soundplan.py
- [X] T035 [US2] camsuggest: đề xuất run-in/follow/pull khi có bằng chứng; phương án mới mặc định có `float: {amp: 0.25}` và run-in với `source: "user-rule"`; `validate()` theo contracts/camera-block.md; `exposed(block, plate)` tính bao đường + float + hits bằng Python trước khi dựng, đánh dấu lộ mép và đề xuất giảm `float.amp` hoặc plate rộng hơn, trong tools/filmcheck/camsuggest.py
- [X] T036 [US2] Lệnh `camera float <film> S# <amp|off>` và `camera hit <film> S# <cue> shake|flash [--amp --decay] | off` trong tools/filmcheck/camcli.py
- [X] T037 [US2] camcheck so kiểu mới và lớp float với bản dựng trong tools/filmcheck/camcheck.py
- [X] T038 [US2] (làm: shot Blender khoá lens+shift theo `path2d`; plate cho AE vẽ dư mép + `S#.json`, `CU.plate` trong kit) `camblock.from_block` trả `overscan = max(scale cực đại đường 2D, 1 + 2·float.amp + biên hits) + 2 %`, máy Blender luôn đứng yên; `blender plate`/`build` dựng plate theo overscan, trong tools/blender/kit/camblock.py và tools/blender/cli.py
- [X] T039 [US2] `learn camera` đo thêm `start_speed`, `follow`, `residual_drift` mỗi shot mẫu trong tools/style-learn/sl/camlib.py và tools/style-learn/sl/camtrack.py

**Checkpoint**: US2 độc lập.

---

## Phase 6: User Story 3 — Thế giới Blender và kit chuyển động AE (P3)

**Goal**: kiểm luật thế giới, plate động máy đứng yên, kit sống nhỏ cho AE.

**Independent Test**: `blender check` báo đúng vi phạm trên cảnh thử; kit sinh khoá tất định.

- [X] T040 [P] [US3] Bài thử worldcheck trên dữ liệu cảnh giả (đếm ≥ 20 trong cảnh rộng, vật đứng thiếu bóng → block, đèn không có vật phát → remind, tiền cảnh mờ) trong tests/filmcheck/test_worldcheck.py
- [X] T041 [P] [US3] Bài thử kit chuyển động: faceSwap đúng 2 khung nhắm quanh t, anticip/settle/shakeDecay/crowd sinh khoá giống nhau giữa hai lần, trong tests/ae/test_motionkit.py
- [X] T042 [US3] Viết `worldcheck.py` chạy trong bpy → blender/check/S#.json `{objects, wide, unshadowed, lights[{name, visible_source}], foreground_blur, issues[{rule, level, note}]}` trong tools/blender/kit/worldcheck.py
- [X] T043 [US3] Lệnh `blender check <film> [S#]` trong tools/blender/cli.py; boardcheck dùng kết quả cho `float_or_shadow`, `light_source`, `enough_objects`, và tính tỉ lệ shot Blender có tiền cảnh mờ của cả phim (nhắc khi < 20 % hoặc > 50 %, mục tiêu khoảng 1/3) trong tools/filmcheck/boardcheck.py
- [X] T044 [US3] (làm: plate động ra `ae/data/plates/S#.mp4`, `CU.plate` nhận mp4 trước png) Plate động máy đứng yên: `dust_beam`, `flicker`, `window_weather` (tất định theo seed) trong tools/blender/kit/fx.py; `blender plate --fx dust,flicker,weather` trong tools/blender/cli.py
- [X] T045 [US3] (làm: nạp qua `bundle.KIT_FILES`, không qua `#include` trong lib.jsx) Viết `motion.jsx` (`CU.faceSwap`, `CU.anticip` {back:0.12, hold:0.08, over:0.06}, `CU.settle`, `CU.shakeDecay`, `CU.crowd` thở 0.25 Hz ±2 %, liếc 2–4 s, chớp 3–5 s theo seed, `CU.crowdReact(layers, t)` phản ứng chung ở mốc, `CU.dustBeam` hạt trong vệt sáng; mọi thứ bake) và nạp từ lib.jsx, trong tools/ae/kit/motion.jsx và tools/ae/kit/lib.jsx
- [X] T046 [US3] Ghi cách dùng kit và luật thế giới (≥ 20 đồ vật, bóng tiếp xúc, nguồn sáng thấy được, khoảng 1/3 shot có tiền cảnh mờ) vào tools/CLAUDE.md và mục Phim After Effects của .claude/skills/film-make/SKILL.md

---

## Phase 7: User Story 5 — Luật âm thanh (P3)

**Goal**: tiếng neo từ 4–6 khung sau từ; giọng hơn nền ≥ 3 dB.

**Independent Test**: quickstart §6.

- [X] T047 [P] [US5] Bài thử: cue neo `word` ra `end(word) + offset_frames` (mặc định 5, kẹp 4–6), không có khoảng lặng thì giữ +4 và `warn: "no_gap"`; mix_report báo từ có `margin_db < 3`, dùng tín hiệu tổng hợp (không dùng tiếng Sonniss), trong tests/filmcheck/test_soundrules.py
- [X] T048 [US5] `offset_frames` và `warn` trong `soundplan.resolve` trong tools/filmcheck/soundplan.py
- [X] T049 [US5] Sau khi trộn, RMS giọng so với RMS tiếng+nhạc theo khung 50 ms trong từng từ → sound/mix_report.json `{words, low, ok}`, in `voice margin` trong `sound mix`; chỉ DSP của xưởng, không mô hình nào, trong tools/filmcheck/soundmix.py
- [X] T050 [US5] Lệnh `sound check <film>` trong tools/filmcheck/soundnotes.py (hoặc CLI sound hiện có) và bin/studio; ghi luật vào tools/ae/SOUND.md

---

## Phase 8: Polish

- [X] T051 [P] Cập nhật CLAUDE.md (mục Phim After Effects: Board, cổng chuyển động > 4, sổ bẫy) và tools/CLAUDE.md
- [X] T052 [P] Ghi tóm tắt Board vào tools/ae/ANIMATIC.md (cột Motion) và tools/ae/CAST.md (thứ tự mới)
- [ ] T053 Chạy 5 bộ test + tests/ae, sửa đến xanh; kiểm SC-008 (phim cũ trùng khoá)
- [X] T054 Bộ thử SC-003/SC-004: phim thử có ≥ 10 lỗi cài sẵn thuộc 11 mục, ghi danh sách mong đợi, đo tỉ lệ Board bắt (≥ 90 %) và thời gian dựng mỗi shot (≤ 15 s), trong tests/filmcheck/fixtures/board_seeded/ và specs/045-whatif-method-ae/quickstart.md
- [ ] T055 Đối chiếu SC-001…SC-008 với quickstart; SC-001 (phim AE ≥ 20 shot đạt bốn ngưỡng) là bài chạy thật, hỏi người dùng trước khi render

---

## Dependencies & Execution Order

- Phase 1 → Phase 2 → các user story.
- US1 cần Phase 2. US4 cần Phase 2 (phần Animatic). US2 dùng `soundplan` (T034) nhưng hits là tuỳ chọn. US3 T043 cần T010 (boardcheck). US5 độc lập.
- Trong mỗi story: test trước, rồi mô-đun lõi, rồi CLI, rồi app/runner.

## Parallel Opportunities

- T006, T007, T008, T009 viết song song (khác tệp).
- Sau Phase 2: US4 (motionmeter), US5 (soundplan/soundmix), US3 T042/T045 có thể làm song song với US1 vì khác tệp. Lưu ý app.js và server.py dùng chung, nên làm tuần tự.

## Implementation Strategy

1. MVP: Phase 1–3 (Board). Dừng, kiểm quickstart §3.
2. Thêm US4 (cổng chuyển động), vì đây là số người dùng đo.
3. US2 → US3 → US5 → Polish. Mỗi phase kết thúc bằng chạy test.
