# Tasks: Remotion, dạng thứ hai của bộ máy trang web

**Input**: `specs/044-remotion-engine/` (plan.md, spec.md, research.md, data-model.md, contracts/cli.md, quickstart.md)
**Tests**: có, vì spec yêu cầu (FR-020, `tests/remotion/run.sh`).

## Phase 1: Setup

- [X] T001 Sửa hiến pháp 4.0.0 → 4.1.0 bằng `/speckit-constitution` trong `.specify/memory/constitution.md`.
  - Nguyên tắc VII ghi Remotion là dạng thứ hai của bộ máy "trang web dựng bằng code".
  - Vẫn là ba bộ máy; phim Remotion không trộn với AE.
  - Remotion là gói npm, xưởng được đóng gói.
  - Thêm một dòng vào lịch sử sửa đổi.
- [X] T002 Tạo `tools/remotion/package.json`.
  - Ghim chính xác, không dùng `^`: `remotion`, `@remotion/bundler`, `@remotion/renderer`, `@remotion/cli`, `@remotion/fonts`, `@remotion/google-fonts` bản `4.0.530`; `react` và `react-dom` bản `19.0.0`; `typescript` bản `5.8.2` (đặt trong dependencies).
  - Thêm `tools/remotion/tsconfig.json` (lấy từ wi-studio).
  - Sinh `package-lock.json` bằng `npm install`.
  - Thêm `tools/remotion/node_modules/` vào `.gitignore`.
- [X] T003 [P] Chép `films/whatif-dark/wi-studio/src/engine/**` sang `tools/remotion/kit/`, giữ nguyên nội dung (gồm `ink.tsx`, `sets/`, `rig.tsx`, `kit.tsx`).
- [X] T004 [P] Chép `films/whatif-dark/wi-skill/scripts/*` (trừ `__pycache__`) sang `tools/remotion/wi/`, giữ nguyên.
  - Chép `wi-skill/LICENSE` sang `tools/remotion/LICENSE-wi`.
- [X] T005 [P] Chép `wi-studio/src/{Root.tsx,index.ts,studio.config.ts,CastSheet.tsx}` sang `tools/remotion/root/`.
  - Đổi `Root.tsx` để đọc `./episodes` do sân khấu sinh ra (chỉ một tập), thay cho danh sách cố định.
- [X] T006 [P] Thêm vào `CREDITS`:
  - Remotion 4.0.530: Remotion License, miễn phí cho cá nhân và tổ chức ≤ 3 người, đọc ngày 2026-12-01.
  - wi-skill: nguyên văn MIT "Copyright (c) 2026 FreshStack".

## Phase 2: Foundational (chặn mọi story)

- [X] T007 Thêm `"remotion"` vào `ENGINES` trong `tools/ae/film.py`.
  - `load()` nhận phim remotion.
  - Lệnh `ae` từ chối phim remotion (mã 2, gợi ý `remotion …`), theo FR-005.
- [X] T008 Viết `tools/remotion/film.py`.
  - Đọc `film.json` và `timeline.json`.
  - Kiểm: `engine == "remotion"`; `slug` khớp `timeline.slug`; segments liền nhau (`a[0] = 0`, `b[i] = a[i+1]`, `b[-1] = total`); mã shot duy nhất.
  - Hàm `ranges(shots)` trả `[a, b)` cho các shot nêu tên.
  - Hàm `marks()` trả `[[a/fps, b/fps, "", S]]`.
  - Hàm `hashes()` trả `kit_hash` và `film_hash` (`shots.tsx`, `index.tsx`, `parts.tsx`, `timeline.json`).
- [X] T009 Viết `tools/remotion/stage.py`, dựng `films/<tên>/.rm/` bằng liên kết mềm (R2).
  - `src/engine` → kit; `src/episodes/<slug>` → phim; `public/<slug>` → `films/<tên>/public`; `out/<slug>` → `films/<tên>/out`; `library` → `$STUDIO_DATA/remotion`; `node_modules` → `tools/remotion/node_modules`.
  - Chép root, sinh `src/episodes/index.ts`.
  - Chạy được nhiều lần (idempotent).
- [X] T010 Viết `tools/remotion/render.mjs` (R3, R4).
  - `bundle` với `webpackOverride` đặt `resolve.symlinks = false`; cache ở `.rm/.bundle/` theo mã băm.
  - Lệnh con `still` / `range` / `full`, chạy qua `tools/render/chrome-gpu.sh` với `chromeMode: 'chrome-for-testing'` và `concurrency: 1`.
  - In một dòng JSON `{renderer, frames}`.
- [X] T011 Viết `tools/remotion/cli.py` (khung lệnh, mã thoát theo `contracts/cli.md`).
  - Thêm `cmd_remotion` vào `bin/studio` (`exec $py tools/remotion/cli.py "$@"`).
  - Thêm `deps remotion` vào `bin/studio`: `npm ci` trong `tools/remotion` và chép thư viện tiếng vào `$STUDIO_DATA/remotion/sfx` khi thiếu.
- [X] T012 [P] Tạo tập mẫu `tools/remotion/template/`: 2 shot, 60 khung, `film.json`, `episode.json`, `timeline.json`, `index.tsx`, `shots.tsx`, `public/voice.wav` (lặng).
- [X] T013 [P] Viết `tests/remotion/run.sh` và `tests/remotion/conftest.py` (pytest, dùng tập mẫu, không mạng).
  - Bỏ qua phần dựng nếu thiếu `node_modules`, kèm thông báo rõ.

## Phase 3: US1, bộ dựng là thành phần của xưởng (P1) 🎯 MVP

**Mục tiêu**: `remotion new`, `build`, `render`, `status` chạy trên tập mẫu.
**Kiểm độc lập**: quickstart mục 1.

- [X] T014 [P] [US1] Test `tests/remotion/test_film.py`:
  - `film.py` từ chối segments hở hoặc chồng nhau, mã trùng, engine khác;
  - `ae` từ chối phim remotion.
- [X] T015 [P] [US1] Test `tests/remotion/test_stage.py`: các liên kết của `.rm/` đúng đích; chạy hai lần không lỗi.
- [X] T016 [US1] `remotion new <phim>` trong `tools/remotion/cli.py`: chép template vào `films/<phim>/` và ghi `film.json` `{"engine":"remotion","slug":…,"fps":30}`.
- [X] T017 [US1] `remotion build <phim> [--shots]`:
  - chạy `tsc --noEmit` trong `.rm`;
  - ghi ảnh giữa mỗi shot ở ¼ cỡ vào `out/.stills/<S>.png`;
  - ghi `out/build.json` (`kind: build`).
- [X] T018 [US1] `remotion render <phim> [--fresh]`:
  - Trước khi dựng: chạy `probe.mjs`; `mode != gpu` thì mã 3, trừ khi config đặt `render software` hoặc `STUDIO_ONLINE=1`.
  - Dựng các đoạn 300 khung vào `out/.parts/`; bị ngắt thì làm tiếp; ghép có khoá khung ở đầu mỗi shot (`tools/ae/splice.py` `key_args`).
  - Sau khi dựng: kiểm khung đen và số khung bằng `total`.
  - Chuyển raw cũ vào `out/.prev/`; ghi `build.json`.
- [X] T019 [US1] `remotion status [<phim>]`:
  - Không phim: node, bản đã ghim, GPU, thư viện tiếng, tổng lượt dựng tháng.
  - Có phim: đã dựng chưa; có cũ so với `kit_hash` / `film_hash` không; điểm duyệt đang chờ.
  - Bộ dựng chung đổi: liệt kê shot dùng phần đổi (tệp kit đổi so với `build.json`, rồi gọi `uses.py`). Làm sau T021.
- [X] T020 [US1] `remotion wi <phim> <script> …` chạy `tools/remotion/wi/<script>.py` với `cwd=.rm`. `voice` có giọng `el:` thì giữ cổng `--yes`.
- [X] T021 [P] [US1] `tools/remotion/uses.py` và lệnh `remotion uses <phim|--all> <hàm…>`; test trong `tests/remotion/test_uses.py`.
- [X] T022 [US1] Test `tests/remotion/test_render.py`: tập mẫu `build` ra 2 ảnh; `render` ra 60 khung (bỏ qua nếu không có GPU hoặc Chrome).

## Phase 4: US2, sửa vài shot (P1)

**Kiểm độc lập**: quickstart mục 2.

- [X] T023 [P] [US2] Test `tests/remotion/test_fix.py`:
  - shot không có → mã 2;
  - số khung raw ≠ `total` → mã 2;
  - sau `fix S2`, khung của S1 bằng bản cũ (băm khung bằng ffmpeg `framemd5`);
  - tổng số khung đúng `total`;
  - `.prev` giữ đúng một bản;
  - chưa có raw → mã 2, gợi ý `remotion render`;
  - không nêu shot → in các shot có code đổi, không dựng gì.
- [X] T024 [US2] Viết `tools/remotion/fixer.py` (R5).
  - Dựng `[a, b-1]` của mỗi shot vào `out/.fix/`, rồi `splice.splice(raw, marks, pieces, new)`.
  - Chưa có `out/<slug>-raw.mp4` → mã 2, gợi ý `remotion render`.
  - Kiểm số khung, đổi raw, giữ `.prev`.
  - Ghi `shot_hashes` (băm mã nguồn từng shot trong `shots.tsx`) vào `build.json`.
- [X] T025 [US2] `remotion fix <phim> S…[,S…] [--no-mix]` trong `cli.py`: gọi `fixer`, rồi (khi không có `--no-mix`) chạy `sfx` → `mixcheck` → `master --skip-render` qua `remotion wi`.
  - Không nêu shot: so `shot_hashes` hiện tại với `build.json`, in các shot đã đổi kèm lệnh gợi ý, thoát mã 2 (FR-011).

## Phase 5: US3, app chỉ đổi khi duyệt (P1)

**Kiểm độc lập**: quickstart mục 3.

- [X] T026 [P] [US3] Test `tests/remotion/test_delivered.py`:
  - tạo hard link giả lập kho app tới `out/<slug>-final.mp4`;
  - chạy `fix` + master;
  - mã băm tệp app không đổi (SC-003).
- [X] T027 [US3] Trong `cli.py`, trước mỗi lần chạy `master`: nếu `out/<slug>-final.mp4` có `st_nlink > 1` thì `unlink` (R6). Ghi chú điều này trong `tools/remotion/CLAUDE.md`.
- [X] T028 [US3] Giao phim: `film replace` nhận phim remotion; ảnh bìa lấy từ `out/.stills/`, `shots.json` lấy từ `film.marks()`. Sửa trong `tools/filmcheck/shotnotes.py` (`replace_video`) nếu cần.

## Phase 6: US4, đủ luồng làm phim (P2)

**Kiểm độc lập**: quickstart mục 4.

- [X] T029 [US4] `tools/filmcheck/tiers.py` `shot_ids` và `tools/filmcheck/shotsexport.py`: phim remotion lấy mốc từ `timeline.json` qua `tools/remotion/film.py`.
- [X] T030 [US4] `tools/filmcheck/qc.py`:
  - tầng 1 (`qc plan`) chạy trên timeline;
  - tầng 2 (`qc shots`) dùng `out/.stills`;
  - tầng 4 có `still_person` và chuyển động từng shot từ raw;
  - ghi `out/shots.json`.
- [X] T031 [US4] `remotion render` chờ điểm Shots (mã 5) khi điểm này đang bật; dùng `point` sẵn có.
- [X] T032 [P] [US4] Test `tests/remotion/test_qc.py`: `shot_ids` và `shots.json` của tập mẫu đúng `[[a/fps, b/fps, set, S]]`.
- [X] T033 [US4] Fix with Claude và `notes`: `tools/runner/agent.py` thêm nhánh remotion (prompt dựng hình và `fix_prompt` gọi `sh bin/studio remotion fix`).
- [X] T034 [US4] Thêm mục "Phim Remotion" vào `.claude/skills/film-make/SKILL.md`: khi nào chọn, các lệnh, sửa từng shot, giao phim, chỉ đổi qua `film replace`.

## Phase 7: US5, app desktop và việc online (P2)

**Kiểm độc lập**: SC-008, SC-009.

- [X] T035 [US5] `tools/studio/studio/api_online.py`: `engine: Literal["page","ae","remotion"]`. Runner online chạy lệnh `remotion` với `STUDIO_ONLINE=1`.
- [X] T036 [P] [US5] `tools/remotion/counter.py` ghi `$STUDIO_DATA/remotion/renders-YYYY-MM.json` (`{at, job, film, kind, frames, where}`, chỉ thêm, không chặn). `render` và `fix` gọi nó; `status` in tổng tháng. Test trong `tests/remotion/test_counter.py`.
- [X] T037 [US5] Bộ cài desktop:
  - `desktop/core-build/build-mac.sh` và `build-linux.sh` chạy `npm ci --omit=dev` trong `tools/remotion`, chỉ giữ compositor đúng nền, bỏ các gói không cần (R8);
  - đo kích thước và ghi vào `research.md` R8;
  - `desktop/core-build/credits-check.py` biết Remotion và wi-skill;
  - kiểm trên máy Client (specs/018): việc remotion chạy ở Host, Client xem và duyệt được (FR-023).
- [X] T045 [P] [US5] Màn hình giấy phép của app desktop ghi Remotion 4.0.530 cùng điều khoản (miễn phí ≤ 3 người) và MIT của wi-skill (FR-024). Sửa nơi app hiển thị CREDITS trong `desktop/`.

## Phase 8: US6, chuyển hai phim mẫu (P2)

**Kiểm độc lập**: quickstart mục 5, SC-004.

- [X] T038 [US6] `remotion new <phim> --from <studio> --slug <slug>` (R12):
  - chép tệp tập, `public/<slug>` và raw sang `films/<phim>/`;
  - ghi `film.json`;
  - không xoá chỗ cũ;
  - không ghi vào video đã giao.
- [X] T039 [US6] Chuyển `snowed-in` sang `films/whatif-snowed-in/`:
  - `remotion render` ra 3600 khung trên GPU;
  - so ảnh giữa 48/48 shot với bản đã giao, SSIM ≥ 0,98;
  - ghi kết quả vào `specs/044-remotion-engine/quickstart.md` mục 5.
- [X] T040 [US6] Chuyển `draw-real` sang `films/whatif-draw-real/`: so số khung và SSIM từng shot như T039.
- [X] T041 [US6] Kiểm nguồn từng tệp `library/sfx` (R9). Nếu nguồn rõ và được phép, đưa vào `tools/remotion/library/sfx/`; nếu không, giữ ở `$STUDIO_DATA` và ghi lý do vào `research.md`.

## Phase 9: Polish

- [X] T042 [P] Ghi lệnh mới vào `CLAUDE.md` (mục phim Remotion), `tools/CLAUDE.md` và `tools/remotion/CLAUDE.md`.
- [X] T043 Chạy `sh tests/remotion/run.sh` và năm bộ test sẵn có (`tests/run.sh`, `tests/filmcheck/run.sh`, `tests/ae/run.sh`, `tests/ui/run.sh`, `tests/render/run.sh`). Sửa tới khi đạt (SC-007).
- [X] T044 Đối chiếu SC-001…SC-009. Đo thời gian `fix` 2 shot và `render` toàn phim snowed-in; ghi kết quả vào `quickstart.md`.

## Dependencies

- T001 đi trước mọi code.
- Phase 1 → Phase 2 → US1.
- US2 cần T018 (đã có raw).
- US3 cần T025.
- US4, US5, US6 cần US1. US6 cần thêm US2 để so khung.
- Polish đi sau cùng.

## Song song

- Phase 1: T003, T004, T005, T006.
- Phase 2: T012, T013 làm cùng lúc với T008–T010.
- US1: T014, T015, T021.
- Sau US1: US4, US5, US6 làm song song được.

## Chiến lược

1. MVP = Phase 1–5 (US1–US3): bộ máy chạy, sửa từng shot, không đụng bản trên app.
2. Sau đó US6, để kiểm bằng phim thật.
3. Rồi US4, US5.
4. Mỗi phase xong thì chạy `tests/remotion/run.sh`.

## Phase 10: Convergence

- [X] T046 Điểm Voice cho phim Remotion: `tools/filmcheck/tiers.py` `_files(d,"voice")` lấy `public/voice.wav`, `episode/words.json`, `episode/episode.json`; `tools/filmcheck/points.py` `reached("voice")` nhận `public/voice.wav`; `tools/filmcheck/voicecheck.py` `run` có nhánh Remotion so lời từng câu (beat `b` của `words.json`) với kịch bản `episode.json`, ghi tầng voice; test trong `tests/remotion/test_qc.py` per FR-017 (partial)
- [X] T047 Điểm Mix cho phim Remotion: `tools/filmcheck/points.py` `reached("mix")` = có `out/<slug>-final.mp4`; kiểm = `out/report.json` có loudness và bản cuối không cũ hơn `public/*.wav`, `episode/episode.json`; vân tay Mix gồm bản cuối và report; test trong `tests/remotion/test_qc.py` per FR-017 (partial)
- [X] T048 `tools/remotion/cli.py` `master()` viết `films/<phim>/poster.jpg` (ảnh 1920 giữa shot đầu có người, hoặc giữa phim) khi phim chưa có; test trong `tests/remotion/` per FR-015 (partial)
- [X] T049 `tools/filmcheck/qc.py` giữ `source` của `out/shots.json` khi chép ra gốc phim per FR-015 (partial)

## Phase 11: Convergence (chạy thử SC-006)

- [X] T050 `tools/remotion/cli.py` `cmd_wi`: `wi voice` đòi `--yes` với mọi giọng không phải `"engine": "kokoro"` (trước chỉ chặn khi ghi `"elevenlabs"`, nên `voice.py` gọi ElevenLabs không cần đồng ý); test trong `tests/remotion/test_qc.py` per Constitution, FR-003 (contradicts)
- [X] T051 Chuyển bước giọng kokoro của hai phim mẫu (`films/whatif-dark/tools-local/kokoro_take.py`, ngoài git) vào `tools/remotion/wi/take.py`; `wi voice` chạy nó bằng Python của thư viện khi `voice.engine` là `"kokoro"` per FR-003 (missing)
- [X] T052 `tools/filmcheck/qc.py` `measure`: phim Remotion lấy chỗ cắt từ `timeline.json` khi đầu vào tầng 1 đã cũ (trước đó dò cảnh trên video, coi chỗ tắt đèn là chỗ cắt); test trong `tests/remotion/test_qc.py` per FR-016 (partial)
