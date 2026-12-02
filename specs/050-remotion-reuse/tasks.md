---
description: "Tasks for 050 Phim Remotion không dựng lại thứ không đổi"
---

# Tasks: Phim Remotion không dựng lại thứ không đổi

**Input**: specs/050-remotion-reuse/ (spec, plan, research, data-model, contracts/cli.md, quickstart)
**Tests**: bắt buộc theo hiến pháp IV (logic quan trọng có test tự động, kèm đo thật).

## Phase 1: Setup

- [X] T001 Thêm vào tests/remotion/rmfake.py các hàm phụ cho phim giả:
  - `FakeEngine` đếm job `video` và `audio` (số khung vẽ, số lần dựng tiếng);
  - phim giả có `timeline.json["audio"]` trỏ tới `public/<slug>/voice.wav`, `sfx.wav`, `music.wav` (vài giây im lặng sinh bằng ffmpeg);
  - job `audio` giả sinh tệp tiếng có độ dài `total/fps`.

## Phase 2: Foundational

- [X] T002 Thêm các hàm sau vào tools/remotion/film.py (theo research R1, R2):
  - `reuse_key(doc)`: SHA-256 16 hex của `kit_hash`, `index.tsx`, `parts.tsx`, phần đầu `shots.tsx` trước `export const S…` đầu tiên, `timeline.json` bỏ khoá `audio`, `episode.json` bỏ khoá `sound`;
  - `audio_key(doc)`: SHA-256 của `timeline["audio"]`, `fps`, `total`, byte các tệp `public/<audio.voice|sfx|music>`, `kit/episode.tsx` và `tools/remotion/package-lock.json`. Trả `None` khi một tệp không đọc được;
  - `audio_cacheable(doc)`: False khi `index.tsx`, `parts.tsx` hoặc `shots.tsx` có `<Audio` hoặc nhập `Audio` từ `remotion`.
- [X] T003 [P] Test các hàm khoá trong tests/remotion/test_reuse.py (lớp `KeyTest`):
  - đổi thân shot S2 → `reuse_key` giữ nguyên, `shot_hashes` đổi;
  - đổi phần đầu `shots.tsx`, `parts.tsx`, một độ dài trong `segments` hoặc tệp kit → `reuse_key` đổi;
  - đổi `timeline.audio.sfxVol` hoặc `episode.sound` → `reuse_key` giữ nguyên;
  - đổi `sfxVol` hoặc byte `sfx.wav` → `audio_key` đổi;
  - `shots.tsx` có `<Audio` → `audio_cacheable` False.

## Phase 3: User Story 1 - Master không vẽ lại bản nháp (P1) 🎯 MVP

**Goal**: `remotion render` dùng lại video thô khi được, chỉ vẽ shot đổi.
**Independent Test**: phim giả dựng hai lần liên tiếp → lần hai `drawn == []`, md5 từng khung giống.

- [X] T004 [US1] Thêm `reuse_plan(doc, fresh, scale)` vào tools/remotion/fixer.py. Hàm trả `(mode, shots, why_full)`, với `mode ∈ {"all", "some", "none"}`.
  - `why_full` thuộc: `"fresh"`, `"no record"`, `"kit or shared code changed"`, `"shot lengths changed"`, `"scale changed"`, `"software render"`, `"frame count"`.
  - Dùng `build.json` (`reuse_key`, `scale`, `renderer`, `shot_hashes`), `splice.frame_count(raw)` và `changed_shots`.
  - `"shot lengths changed"` được tính khi danh sách `(shot, a, b)` của `segments` khác bản lưu. Lưu thêm `segments_key` để phân biệt lý do này với `"kit or shared code changed"`.
- [X] T005 [US1] Sửa `render()` trong tools/remotion/fixer.py:
  - `mode == "none"`: không vẽ, không đụng `.parts`. Vẫn gọi `sound()`; tiếng có thể đã đổi, nên mux lại khi tiếng mới (US2) hoặc giữ nguyên video thô khi tiếng giống.
  - `mode == "some"`: gọi `fix(doc, shots)`.
  - `mode == "all"`: chạy như cũ.
  - Hồ sơ ghi thêm `reuse_key`, `segments_key`, `scale`, `reused`, `drawn`, `why_full`, và chỉ ghi sau khi kiểm số khung đạt.
  - `fix()` cũng ghi `reuse_key`, `segments_key` và `scale` = 1.
- [X] T006 [US1] Sửa `cmd_render` trong tools/remotion/cli.py để in dòng `render: reusing <phim>-raw.mp4: N shots to draw (…)`, hoặc dòng cũ kèm `(full: <why_full>)`, theo contracts/cli.md. Mã thoát giữ nguyên.
- [X] T007 [P] [US1] Test trong tests/remotion/test_reuse.py (lớp `RenderReuseTest`), dùng `FakeEngine`:
  - lần hai không vẽ khung nào, md5 khung giống;
  - đổi S2 → chỉ vẽ khung S2, các khung khác giống md5;
  - đổi `parts.tsx` → vẽ toàn phim, `why_full = "kit or shared code changed"`;
  - đổi độ dài shot → `"shot lengths changed"`;
  - `--fresh` → `"fresh"`;
  - hồ sơ `renderer = "software"` → vẽ toàn phim;
  - hồ sơ cũ thiếu `reuse_key` → `"no record"`;
  - video thô sai số khung → `"frame count"`;
  - ngắt giữa chừng (FakeEngine ném lỗi) → video thô và `build.json` giữ nguyên.

**Checkpoint**: `sh tests/remotion/run.sh` đạt. US1 dùng được.

## Phase 4: User Story 2 - Không dựng lại tiếng khi tiếng không đổi (P2)

**Goal**: render và fix dùng lại tiếng khi `audio_key` trùng.
**Independent Test**: fix 1 shot hai lần → lần hai `sound == "reused"`, byte tiếng giống.

- [X] T008 [US2] Sửa `sound(doc, br, out)` trong tools/remotion/fixer.py:
  - đọc và ghi `out/.cache/sound-<audio_key>.aac` (chỉ giữ một tệp);
  - dùng lại khi khoá trùng, `audio_cacheable`, và độ dài (ffprobe) lệch ≤ 1 khung so với `total/fps`;
  - nếu không thì dựng rồi lưu;
  - trả `(path, "reused" | "rendered", key)`.
  
  Sửa chỗ gọi trong `render()` và `fix()`, ghi `audio_key` và `sound` vào hồ sơ. Trong `render()` ở `mode == "none"`: khi `audio_key` giống hồ sơ thì giữ nguyên video thô, khi khác thì mux tiếng mới vào video thô.
- [X] T009 [US2] In dòng `sound: reused|rendered (key …)` trong tools/remotion/cli.py cho `cmd_render` và `cmd_fix`, theo contracts/cli.md.
- [X] T010 [P] [US2] Test trong tests/remotion/test_reuse.py (lớp `SoundCacheTest`):
  - fix hai lần → lần hai không có job `audio`, byte AAC giống;
  - đổi `sfxVol` hoặc byte `sfx.wav` → dựng lại;
  - tệp cache bị cắt ngắn → dựng lại;
  - `shots.tsx` có `<Audio` → luôn dựng;
  - thư mục `.cache` chỉ còn một tệp.

**Checkpoint**: `sh tests/remotion/run.sh` đạt.

## Phase 5: User Story 3 - Lưới chuyển động nhanh (P3)

**Goal**: motiongrid giải mã video một lượt, ảnh ra như cũ.
**Independent Test**: so cách mới với cách cũ trên video thử.

- [X] T011 [US3] Viết lại vòng lấy khung trong tools/remotion/wi/motiongrid.py theo research R3:
  - gom mọi khung của mọi job thành một danh sách tăng dần;
  - với mỗi nhóm khung liền nhau (≤ 2 000 phần tử, hoặc cách nhau > 300 khung thì sang nhóm mới), chạy một ffmpeg `-ss <a/fps>` cộng `select='eq(n\,…)+…'` (n tương đối), `scale=480:270`, `-fps_mode passthrough`, `-f rawvideo -pix_fmt rgb24 -`;
  - cắt stdout thành các khối 480×270×3 byte;
  - giữ nhãn, bố cục 6 cột, JPEG `quality=85` và tên tệp ra như cũ;
  - in dòng cuối `motiongrid: <n> frames, <m> sheets, <s> s`.
- [X] T012 [P] [US3] Test trong tests/remotion/test_motiongrid.py:
  - sinh video thử 300 khung có số khung in trên hình (ffmpeg `drawtext` hoặc màu theo khung) và `timeline.json` giả;
  - chạy cách cũ (hàm tham chiếu trong test) và cách mới cho 3 shot và cho `--range`;
  - cùng kích thước tờ, sai khác điểm ảnh trung bình < 1/255, đúng thứ tự khung;
  - cách mới chạy đúng 1 lệnh ffmpeg cho mỗi nhóm.

## Phase 6: User Story 4 - qc shots chỉ đo lại shot đã đổi (P4)

**Goal**: qc shots tăng dần cho phim Remotion, kết quả bằng qc đầy đủ.
**Independent Test**: đổi shot đầu, giữa, cuối → danh sách lỗi tăng dần bằng `--full`.

- [X] T013 [US4] Sửa `run()` trong tools/filmcheck/shotcheck.py:
  - phim Remotion: sau khi đo, lưu `.check/shots/frames.json` theo data-model (`version`, `base`, `mode`, `shot_hashes`, `frames`, `motion`);
  - `base` = SHA-256 của `reuse_key`, `public/voice.wav`, `episode/words.json`, tệp phong cách và mode;
  - không xoá JPEG của shot dùng lại.
- [X] T014 [US4] Thêm nhánh tăng dần trong tools/filmcheck/shotcheck.py `run(..., full=False)`:
  - điều kiện: phim Remotion, `frames.json` có, `base` trùng, mode giống, không `full`. Ở mode `video`: `frames.json` ghi thêm `raw_at` (giờ của hồ sơ dựng lúc đo); nếu từ đó có lần dựng hay fix nào không giữ nguyên khung cũ (hồ sơ `exact` false, hoặc `kind` = render vẽ toàn phim) thì đo đầy đủ (analyze R1);
  - tập đo lại = shot có mã khác hoặc mới, cùng shot liền trước và liền sau theo thứ tự `shots`;
  - chỉ gửi khung của tập này cho `rmfilm.frames` và `shots.mjs` (given), rồi ghép với bản ghi cũ theo `key`;
  - chạy `score`, `shot_grammar`, `motion_rules` trên toàn bộ;
  - ghi `measures.incremental = {"redrawn": [...], "reused": n}` và in `  incremental: …` theo contracts/cli.md.
- [X] T015 [US4] Gán nhãn theo shot trong `shot_grammar` (tools/filmcheck/shotcheck.py):
  - `labels.json` thêm `shot_hashes`;
  - khi `fingerprint` khác nhưng `labeler.version()` giống và có `shot_hashes`, chỉ gọi `labeler.label` cho các shot trong tập đo lại (sheet chỉ gồm các shot đó), rồi ghép với nhãn cũ;
  - in `labels: N relabelled, M reused`.
- [X] T016 [US4] Thêm cờ `--full` cho `qc shots` trong tools/filmcheck/cli.py và truyền vào `shotcheck.run`. Phim không phải Remotion bỏ qua cờ này.
- [X] T017 [P] [US4] Test trong tests/remotion/test_qc_incremental.py, dùng phim Remotion giả, `rmfilm.frames` và `labeler.label` giả (không gọi `claude`):
  - đổi S1, S(giữa), S(cuối) → `issues` tăng dần bằng `--full` (cùng `ref`, `rule`, `severity`);
  - tập đo lại gồm shot kề bên;
  - đổi `words.json` hoặc mode → đo đầy đủ;
  - nhãn chỉ gọi cho tập đo lại;
  - phim trang web không đổi hành vi.

## Phase 7: Polish

- [X] T018 [P] Cập nhật tools/remotion/CLAUDE.md: dùng lại video thô và tiếng, khi nào dùng `--fresh`, `qc shots --full`.
- [X] T019 [P] Cập nhật mục "Phim Remotion" trong .claude/skills/film-make/SKILL.md:
  - nháp → kiểm hết → một fix → master dùng lại;
  - lưới chuyển động cho cả phim giờ chạy được.
- [X] T020 Chạy đủ các bộ test: `sh tests/run.sh`, `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/ui/run.sh`, `sh tests/render/run.sh`. Ghi kết quả. Thêm một test trong tests/remotion/test_reuse.py: đường `cli.py fix` (đường mà app và nút "Fix with Claude" gọi) in `sound: reused` ở lần fix thứ hai (FR-013).
- [X] T021 Ghi vào specs/050-remotion-reuse/quickstart.md, mục "Kết quả đo":
  - thời gian SC-003, SC-004 đo bằng các test giả và video thử;
  - phép ước SC-006 từ số đo từng bước của whatif-ngu-ho.
  
  Người dùng quyết định (2026-12-03): **không** đo thật trên whatif-new-school. Đo thật SC-001…SC-005 làm trên whatif-ngu-ho sau khi gộp 049 và 050, và ghi rõ là chưa chạy.

## Dependencies & Execution Order

- T001 → T002 → T003. Sau Phase 2, US1 (T004–T007) chạy trước.
- US2 (T008–T010) dựa vào `audio_key` (T002) và chỗ gọi `sound()` trong `render()` (T005). Làm sau US1.
- US3 (T011–T012) độc lập, làm song song được sau Phase 1.
- US4 (T013–T017) dựa vào `reuse_key` (T002).
- Polish sau cùng.

## Parallel Example

- Sau T002: T003 song song với T011 và T012 (motiongrid độc lập).
- Trong US4: T017 viết song song với T013–T016 (khác tệp).

## Implementation Strategy

- MVP = Phase 1, 2 và 3 (US1). Kiểm chứng xong rồi commit.
- Sau đó US2 → US3 → US4. Mỗi story xong thì chạy `sh tests/remotion/run.sh` và `sh tests/filmcheck/run.sh`, rồi commit chỉ các tệp đã nêu.

## Phase 8: Convergence

- [X] T022 Đếm vào bộ đếm lượt dựng (tools/remotion/counter.py qua `cmd_render` trong tools/remotion/cli.py) đúng số khung thực sự vẽ: 0 khi dùng lại toàn bộ, tổng khung các shot vẽ lại khi chỉ vẽ một phần, `total` khi vẽ toàn phim; có test trong tests/remotion/test_reuse.py per FR-004 (partial)
