# Tasks: Chọn góc máy theo ngữ pháp cắt của video mẫu

**Input**: specs/043-shot-angles/ (plan.md, spec.md, research.md, data-model.md, contracts/)
**Tests**: có (hiến pháp IV: logic quan trọng PHẢI có test tự động).

## Phase 1: Setup

- [x] T001 Thêm lệnh `angles …` và `qc angles` vào bin/studio (chuyển tới tools/filmcheck/cli.py, như `camera …`)
- [x] T002 [P] Thêm `ANGLE_RULES = ("cut_180", "cut_jump", "eyeline_flip", "travel_flip")` vào tools/filmcheck/tiers.py; `add_exception` từ chối các luật đó khi có `STUDIO_JOB`, ghi `by: user`

## Phase 2: Foundational

- [x] T003 tools/filmcheck/blocking.py: `load(film_dir)` đọc và kiểm `blocking.json` theo data-model.md (mỗi shot thuộc đúng một cảnh hoặc không thuộc cảnh nào = insert; `view` tồn tại trong `views` của bối cảnh; người trong `frame` có trong `cast`; chỗ đứng trong `floor`), lỗi `BlockingError` có mã shot
- [x] T004 tools/filmcheck/blocking.py: lớp `View` (chiếu theo contracts/blocking.md: `project`, `floor`, `person(at, h)` → chân, đỉnh đầu, chiều cao px, `flip`; `height` eye/high/top/low theo góc nghiêng R5/data-model), `angle_between(v1, v2)` trên sàn, `side(view, line)` (A/B/on, ngưỡng 0,25 m), `cast_at(scene, shot)` (ghi đè theo shot), `line_of(scene, shot)` (R2: cặp chính, một người theo hướng mặt, `line_reset`), `size_of(view, cast, frame, start_scale, thresholds)` (R5)
- [x] T005 [P] tests/filmcheck/test_blocking.py: chiếu khớp `films/move-demo/plan/proj.py` cho cùng camera (±1 px); phía A/B/on; góc giữa hai hướng; height theo pitch; size theo ngưỡng; lỗi kiểm định dạng có mã shot

## Phase 3: User Story 1 — Sơ đồ bối cảnh (P1) 🎯 MVP

**Goal**: sơ đồ nhìn từ trên mỗi cảnh, mỗi shot biết hướng máy và phía.
**Independent Test**: phim tổng hợp 1 bối cảnh, 2 người, 8 shot → ảnh sơ đồ có đường 180°, 2 người, 8 hướng máy đánh số; `angles map --json` cho mỗi shot cảnh, hướng, phía, cỡ ước.

- [x] T006 [US1] tools/filmcheck/anglemap.py: `draw_map(bk, scene, out)` vẽ PNG 1000×800 bằng Pillow: sàn, đường 180° (đỏ) kéo dài, hai nửa sàn tô nhạt (A xanh, B cam), người (chấm + mũi tên hướng mặt + tên), hướng máy (tam giác góc nhìn theo `lens`, số shot), chú thích
- [x] T007 [US1] tools/filmcheck/anglecli.py: `angles map <phim> [--scene] [--json]` → `angles/map-<cảnh>.png`, in bảng shot; `angles place <phim> [S] [--json]` ghi `ae/data/place.json` theo contracts/blocking.md (`x, y, scale, flip`, cảnh báo `off_frame`)
- [x] T008 [P] [US1] tests/filmcheck/test_anglemap.py: ảnh đúng kích thước, có điểm ảnh màu đường 180° và màu hai nửa sàn; `place.json` đúng cho một người ở giữa khung

## Phase 4: User Story 2 — Kiểm từng chỗ cắt (P1)

**Goal**: `qc angles` báo luật liền mạch (chặn) và ngữ pháp (báo); cổng `ae render`.
**Independent Test**: phim tổng hợp có 1 vượt 180°, 1 cắt giật, 1 hướng nhìn đảo bên, 1 chuỗi 6 shot cùng cỡ → 4/4 lỗi đúng mã shot; phim sạch → 0.

- [x] T009 [US2] tools/filmcheck/angles.py `check(film_dir)`: mỗi chỗ cắt cùng cảnh: `cut_180` (R2; bỏ qua khi shot trước có `line_reset` hoặc một shot nằm trên đường), `cut_jump` (R3: cùng tập người, cùng cỡ, góc < 30°, máy cách < 1 m; cùng view khác cỡ ≥ 1 bậc thì không), `eyeline_flip` và `travel_flip` (R4, bỏ |dot| < 0,2); mốc giây từ `timing.json` (hoặc `shots.json`); mỗi lỗi có `have`, `want`, `fix`
- [x] T010 [US2] tools/filmcheck/angles.py `grammar_check`: so cả phim với `grammar.json` của phong cách: `grammar_step` (mỗi nhóm lệch > 15 điểm), `grammar_run` (chuỗi cùng cỡ > `run_p95`), `grammar_angle` (eye < 80 % hoặc high ngoài huge > 2× mẫu), `grammar_end` (shot cuối ngắn hơn trung vị hoặc không kéo ra khi `pull_share` ≥ 0,3); chỉ cảnh báo
- [x] T011 [US2] tools/filmcheck/angles.py `run()` lưu tier `angles` (fingerprint = blocking.json + film.json shots/shot_plan + timing), áp ngoại lệ; `gate(film_dir)` như `depthcheck.gate` (phim không có `blocking.json` → []); thiếu sơ đồ thì chỉ chạy ngữ pháp và ghi `map_missing: true`
- [x] T012 [US2] tools/filmcheck/cli.py: `qc-angles` (in dòng theo contracts/cli.md, mã 1 khi còn lỗi chặn); tools/ae/cli.py: gọi `angles.gate()` cạnh `depthcheck.gate()` trước `ae render`
- [x] T013 [P] [US2] tests/filmcheck/test_angles.py: phim 4 lỗi cài sẵn → đúng 4 lỗi đúng shot (SC-001); phim sạch → 0; miễn → "excepted", bị từ chối khi `STUDIO_JOB`; gate chặn khi chưa chạy/cũ/còn lỗi; phim không blocking → gate [] và `map_missing`; 60 shot ≤ 10 s (SC-006)

## Phase 5: Ngữ pháp cắt của phong cách (FR-007, nền của US2/US3)

- [x] T014 tools/style-learn/sl/grammar.py + lệnh `learn grammar <bộ> [--write <style>]` trong tools/style-learn/learn.py: tính theo R6 từ `references/<bộ>/profile/v*/shots.json` (chỉ shot có `scale`, không `short`), ghi `my-styles/<style>/grammar.json` theo data-model.md
- [x] T015 [P] tests/learn/test_grammar.py: bộ tổng hợp biết trước bước đổi cỡ, góc, chuỗi, cặp chuyển → đúng số; `--write` không đụng tệp khác của phong cách
- [x] T016 Chạy `learn grammar whatif-long --write bright-suburb`; so với camera-042 §2–3 (SC-005, ±2 điểm), ghi kết quả vào specs/043-shot-angles/HANDOFF.md

## Phase 6: User Story 3 — Gợi ý theo chuỗi (P1)

**Goal**: 2–3 phương án mỗi shot, chuỗi ★ 0 lỗi chặn, khớp ngữ pháp.
**Independent Test**: phim tổng hợp có cảnh hội thoại 6 shot + cảnh một người → ★ 0 lỗi chặn, có ≥ 1 ots, phân bố bước trong ±15 điểm.

- [x] T017 [US3] tools/filmcheck/angles.py `candidate_views(bk, scene)`: hướng đã có + hướng sinh (R8: two, ots_A/B, single_A/B, wide, high cho huge; một người: front3q, side, back), gộp với hướng đã có khi vị trí < 0,5 m và góc < 10°; hướng mới `needs_plate: true`, tên `<set>_<kiểu>_<người>`
- [x] T018 [US3] tools/filmcheck/angles.py `suggest(film_dir, style, scenes, keep_chosen)`: Viterbi theo R7 (trạng thái = hướng × cỡ đạt được với start_scale 1,0–2,0; chuyển ∞ khi vi phạm luật chặn; chi phí ngữ pháp từ `grammar.json`; giữ shot đã chọn); phương án 2–3 khác cỡ hoặc góc ≥ 30°; bằng chứng = cặp shot mẫu của `pairs` + khung từ `my-styles/<style>/camera/` nếu có; shot cuối theo `end`; ghi `angles/options.json`; thiếu `grammar.json`/nhãn → lỗi mã 2 kèm lệnh (FR-013)
- [x] T019 [US3] tools/filmcheck/anglecli.py: `angles suggest|choose|show` (choose ghi `shot_plan.<S>.angle` và `size`, thêm view mới vào `blocking.json → views`; `--by owner` từ chối trong việc); tools/ae/film.py kiểm `shot_plan.<S>.angle`; tools/filmcheck/camsuggest.py dùng `angle.size` khi có
- [x] T020 [US3] tools/filmcheck/anglecli.py `angles plates <phim> [--chosen]`: vẽ ảnh nền tĩnh cho view thiếu `plate` bằng Blender của xưởng (bối cảnh `can_render`), ghi `ae/data/plates/<view>.png` và `plate` vào blocking.json; mã 3 khi thiếu Blender (không vẽ cách khác)
- [x] T021 [P] [US3] tests/filmcheck/test_angles.py thêm: suggest trên phim tổng hợp → ★ 0 lỗi chặn (SC-002), có ots trong hội thoại, phân bố bước trong ±15 (SC-003), 100 % có bằng chứng (SC-004), giữ shot đã chọn, mã 2 khi thiếu grammar

## Phase 7: Video demo (SC-007)

- [x] T022 [US3] Làm phim `films/angles-demo` theo skill film-make (giai đoạn thử, bỏ qua điểm duyệt): bright-suburb, ball@3, kitchen, 2 nhân vật, 8–10 shot; `blocking.json` → `angles suggest` → `choose --all-star` → `angles plates --chosen` → `angles place` → jsx → `camera suggest` → `qc angles` (0 chặn) → `ae build/render`; xem khung dày qua mọi chỗ cắt; gửi video + sơ đồ cho người dùng

## Phase 8: User Story 4 — Storyboard (P2)

**Goal**: xem chuỗi theo cảnh, sơ đồ + ảnh thử + dấu lỗi.
**Independent Test**: `angles board` của phim demo ra 1 ảnh mỗi cảnh; app trang Camera có nút Storyboard, đổi phương án tạo dấu lỗi ≤ 2 s.

- [x] T023 [US4] tools/filmcheck/anglemap.py `draw_board(...)` + `angles board <phim> [--scene]` → `angles/board-<cảnh>.jpg` (R10)
- [x] T024 [US4] tools/studio: `GET /api/v1/jobs/{id}/angles` và `/angles-file/{path}` (chỉ `angles/`, `camera/stills/`) trong studio/filmsteps.py hoặc api; tools/studio/static/app.js: nút Storyboard ở trang Camera, mỗi cảnh một hàng, dấu lỗi tại chỗ cắt, cập nhật sau `camera-choose`/`angles-choose`
- [x] T025 [P] [US4] tests/ui: endpoint trả đúng cảnh/shot, từ chối đường dẫn ngoài; tests/filmcheck/test_anglemap.py: board có đúng số ô

## Phase 9: Polish

- [x] T026 [P] .claude/skills/film-make/SKILL.md (mục Phim After Effects: bước Angles giữa Cast và Camera), tools/CLAUDE.md, CLAUDE.md (dòng specs/043)
- [x] T027 Chạy `sh tests/run.sh`, `tests/filmcheck/run.sh`, `tests/learn/run.sh`, `tests/ae/run.sh`, `tests/ui/run.sh`; ghi kết quả

## Dependencies

Setup → Foundational (T003–T005) → US1 (T006–T008) → US2 (T009–T013) → Grammar (T014–T016) → US3 (T017–T021) → Demo (T022) → US4 (T023–T025) → Polish. T010 cần T014 để chạy thật (test dùng grammar tổng hợp).

## Parallel

T002 ∥ T001; T005 ∥ T004 sau T003; T008 ∥ T007; T013, T015, T021, T025 viết song song với phần code cùng phase.

## Implementation Strategy

MVP = US1 + US2 (sơ đồ + kiểm, chặn phim kém). Rồi grammar + US3 (gợi ý), demo, US4.
