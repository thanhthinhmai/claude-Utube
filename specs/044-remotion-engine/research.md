# Research: 044 Remotion engine

## R1. Bộ dựng chung và các bước What If nằm ở đâu
- **Decision**: chia `tools/remotion/` thành ba phần.
  - `kit/` = `wi-studio/src/engine/` (anim, episode, fonts, furnish, index, ink, kit, light, props, rig, room, ui, sets/).
  - `root/` = `Root.tsx`, `index.ts`, `studio.config.ts`, `CastSheet.tsx`, sửa để chỉ đăng ký tập của sân khấu.
  - `wi/` = `wi-skill/scripts/*`, chép nguyên.
- **Rationale**: khuôn giống `tools/ae/kit/` (FR-002). Q3 = A: script giữ nguyên.
- **Alternatives**:
  - Gộp các bước What If vào `tools/filmcheck`: để sau (Q3).
  - Mỗi phim chép một bộ dựng: trái FR-002.

## R2. Script chạy theo cwd: chạy chúng ở đâu
- **Fact**: `wi.py` đặt `STUDIO = cwd` và tìm `src/episodes/<slug>`, `public/<slug>`, `out/<slug>`, `library/sfx`. Tệp tập import `'../../engine'`.
- **Decision**: `tools/remotion/stage.py` dựng `films/<tên>/.rm/` bằng liên kết mềm:

  | Liên kết trong `.rm/` | Trỏ tới |
  |---|---|
  | `src/engine` | `tools/remotion/kit` |
  | `src/episodes/<slug>` | `films/<tên>/episode/` |
  | `src/Root.tsx`, `src/index.ts` | sinh ra, chỉ đăng ký tập này |
  | `public/<slug>` | `films/<tên>/public` |
  | `out/<slug>` | `films/<tên>/out` |
  | `library` | thư viện tiếng (R9) |
  | `node_modules` | `tools/remotion/node_modules` |

  - Mọi lệnh chạy script What If với `cwd=.rm`.
  - `.rm/` có thể xoá; mỗi lệnh dựng lại nó.
- **Rationale**: không sửa một dòng script hay tệp tập. Phim vẫn ở `films/<tên>/` như phim AE.
- **Alternatives**:
  - Biến môi trường `WI_STUDIO`: phải sửa `wi.py`, trái Q3.
  - Chép phim vào wi-studio: mất "phim là thư mục riêng".

## R3. Bundle qua liên kết
- **Decision**: `render.mjs` gọi `bundle({entryPoint: .rm/src/index.ts, publicDir: .rm/public, webpackOverride})`.
  - `webpackOverride` đặt `resolve.symlinks = false`; `.rm/tsconfig.json` được ghi với `preserveSymlinks: true` để `tsc` cũng tìm theo đường dẫn trong `.rm`, để `'../../engine'` và `node_modules` được tìm theo đường dẫn trong `.rm`.
  - Bundle được cache theo mã băm của kit + phim, nằm ở `.rm/.bundle/`.
- **Rationale**: webpack mặc định đổi liên kết thành đường thật. Khi đó tệp tập ở `films/<tên>/` sẽ không thấy `engine` hay `node_modules`.
- **Alternatives**: alias `@kit`: phải sửa import trong tệp tập.
- **Check**: test có một tập mẫu 2 shot bundle được qua sân khấu (`tests/remotion/test_render.py`).
- **Màu**: phần video ghi `pixelFormat: yuv420p`, `colorSpace: bt709`. Mặc định (ảnh jpeg) ra `yuvj420p` dải đầy, khác thông số của shot mới trong `splice.py`, nên `fix` sẽ mã hoá lại cả phim thay vì chép nguyên.

## R4. Dựng trên GPU
- **Decision**: `render.mjs` dùng `@remotion/renderer`, gọi `renderMedia` / `renderStill` với:
  - `browserExecutable = tools/render/chrome-gpu.sh`
  - `chromeMode: 'chrome-for-testing'`, `concurrency: 1`
  - `frameRange`
  - Ghi theo đoạn 300 khung (10 s) vào `out/.parts/`: bị ngắt thì làm tiếp từ đoạn còn thiếu (FR-010). Ghép xong bằng `splice.assemble` hoặc concat có khoá khung ở đầu mỗi shot (`splice.key_args`).
  - Trước khi dựng, chạy `node tools/render/probe.mjs`. `mode != gpu` thì dừng với mã 3 và lời sửa, trừ khi config đặt `render software` hoặc là việc online.
  - Sau khi dựng, kiểm khung đen bằng `filmcheck` có sẵn và kiểm số khung bằng `splice.frame_count`.
- **Rationale**: đúng các lệnh tay đã chạy cho snowed-in v4 (GPU, 3600 khung). Bộ phát hiện GPU dùng chung với specs/019.
- **Alternatives**: gọi CLI `npx remotion render`: khó cache bundle và khó dựng nhiều khoảng trong một lượt.

## R5. Sửa vài shot
- **Decision**: `fixer.py`:
  1. Đọc `timeline.json → segments[].shot/a/b` (khoảng `[a, b)`).
  2. Kiểm shot nêu tên có tồn tại. Kiểm `total` và độ dài shot không đổi so với `out/<slug>-raw.mp4`: số khung video khác `total` thì từ chối, mã 2, gợi ý `render` (edge case "shot đổi độ dài").
  3. Dựng mỗi shot `frameRange [a, b-1]` vào `out/.fix/<S>.mp4`.
  4. `splice.splice(raw, marks, pieces, new_raw)`:
     - `marks` = `[[a/fps, b/fps, "", S]]`
     - `pieces` = `{S: (clip, 0)}`
     - Video có khoá khung ở đầu shot thì các shot khác chép bit-for-bit, không thì mã hoá một lần.
  5. Kiểm số khung bằng `total`.
  6. Chuyển raw cũ vào `out/.prev/` (giữ đúng một bản), đặt raw mới.
  7. Chạy lại `sfx` / `mixcheck` / `master --skip-render` khi có tiếng (bước tiếng không dựng lại hình).
- **Rationale**: dùng lại phần ghép theo khung đã test của `ae fix` (specs/032, 038 SC-002). Đúng memory "partial re-render".
- **Alternatives**: script ghép riêng như `$SP/splice.py`: trùng lặp với `tools/ae/splice.py`.

## R6. Master không ghi vào tệp đã giao
- **Fact**: `master.py` ghi `out/<slug>/<slug>-final.mp4` tại chỗ. Tệp này đang chung inode với bản trên app (lỗi đã gặp ngày 2026-12-01).
- **Decision**: script vẫn giữ nguyên. Lệnh xưởng bọc ngoài (`cli.py`):
  - Trước master, nếu `-final.mp4` có `st_nlink > 1` thì `os.unlink` nó (tách liên kết, bản app giữ nội dung cũ), rồi để master ghi tệp mới.
  - Giao phim luôn đi qua `film replace` (chép hoặc hard link bản mới, giữ một bản trước).
  - Test: băm tệp app trước và sau `fix` + master phải bằng nhau (SC-003).
- **Alternatives**: sửa `master.py` ghi tên mới: trái Q3.

## R7. Nối vào luồng sẵn có
- `tools/ae/film.py`: `ENGINES = ("page","ae","remotion")`; `load()` nhận `remotion`. Lệnh `ae` từ chối phim `remotion` và ngược lại (FR-005).
- `qc` / `tiers.shot_ids` / `shotsexport`: phim `remotion` lấy mốc shot từ `timeline.json` (`[a/fps, b/fps, set, S]`). Ảnh tầng 2 lấy từ `remotion build` (một ảnh giữa mỗi shot, `out/.stills/`). `still_person` và chuyển động lấy từ video.
- `notes` / `shotnotes.replace_video` dùng nguyên. Fix with Claude: `agent.py` thêm nhánh `remotion` với `fix_prompt` gọi `sh bin/studio remotion fix`.
- `api_online.py`: `engine: Literal["page","ae","remotion"]`.
- Điểm duyệt: dùng nguyên `point`/`review`. `remotion render` chờ điểm Shots nếu nó đang bật (giống `render` của trang web).

## R8. Desktop và online
- **Decision**: bộ cài chạy `npm ci --omit=dev` trong `tools/remotion/` lúc dựng bộ cài, giữ `@remotion/compositor-<nền>` đúng nền. Thêm `typescript` vào dependencies, vì `build` cần kiểm kiểu.
  - Chrome: dùng Chromium đầy đủ đã đóng sẵn (specs/019) qua `chrome-gpu.sh`.
  - `credits-check.py` thêm Remotion và wi-skill MIT.
  - Runner online: cùng gói, software được phép theo `probe.mjs`; mỗi lượt `render` / `fix` của việc online ghi `counter.py` (R10).
- **Rationale**: SC-008, dựng được trên máy sạch mà không cài thêm.
- **Size** (đo 2026-12-01, T037): `npm ci --omit=dev` rồi bỏ compositor khác nền còn **426 MB** chưa nén (`@remotion` 150 MB, `@rspack` 113 MB, `@babel` 37 MB, `typescript` 23 MB). Không bỏ được `@remotion/studio` vì `@remotion/bundler` cần nó. Bộ cài macOS vẫn dưới giới hạn 1,9 GB nén; bộ Linux/WSL cài trong `deploy/core.Dockerfile`.

## R9. Thư viện tiếng
- **Fact**: `wi-studio/library/sfx` (1,3 MB) gồm các tệp `<tên>-<băm>.mp3` do `sfx.py` tạo hoặc tải.
- **Decision**: chưa đưa vào git cho tới khi kiểm nguồn từng tệp (task riêng).
  - Lệnh dùng `$STUDIO_DATA/remotion/sfx`. Trên máy phát triển, `remotion status` báo khi thiếu và `deps remotion` chép từ wi-studio cũ.
  - Không bao giờ đưa tiếng có Sonniss vào mô hình AI. Thư viện này không chứa Sonniss.
- **Alternatives**: đưa vào git ngay: chưa rõ giấy phép từng tệp, trái II.
- **Kiểm nguồn (T041, 2026-12-01)**: cả 40 tệp đều do `sfx.py` sinh bằng API sound-generation của ElevenLabs trên tài khoản của chủ xưởng (tên `<clip>-<băm prompt>.mp3`), không tải từ nguồn khác, không có Sonniss. Quyền dùng theo gói ElevenLabs lúc sinh tệp; repo không ghi được gói đó và bộ cài sẽ giao tệp cho máy khác. **Quyết định**: không đưa vào git hay bộ cài; giữ ở `$STUDIO_DATA/remotion/sfx` (máy chủ xưởng, `deps remotion` chép từ wi-studio cũ). Máy khác thiếu tệp thì `sfx` phải sinh lại, tốn ký tự ElevenLabs: lệnh xưởng bỏ `ELEVENLABS_API_KEY` khỏi `sfx` trừ khi `STUDIO_RM_PAID=1` (người dùng đồng ý).

## R10. Đếm lượt dựng
- **Decision**: `counter.py` cộng một dòng vào `$STUDIO_DATA/remotion/renders-YYYY-MM.json`, gồm `{at, job, film, kind: render|fix, frames, where: online|local}`.
  - Chỉ đếm, không chặn (Q1 = B).
  - `remotion status` in tổng tháng.
- **Rationale**: SC-009, đối chiếu với số việc online đã chạy.

## R11. Giấy phép
- Remotion License (đọc ngày 2026-12-01): miễn phí cho cá nhân và tổ chức ≤ 3 người; bản 4.x. Ghi vào CREDITS cùng phiên bản đã ghim.
- wi-skill: MIT, "Copyright (c) 2026 FreshStack". Giữ nguyên văn ở `tools/remotion/LICENSE-wi` và CREDITS.
- Lên Remotion 5 phải đi spec-kit (FR-025). `package.json` ghim `4.0.530` không có `^`.

## R12. Chuyển phim mẫu
- **Decision**: `remotion new <tên> --from films/whatif-dark/wi-studio --slug snowed-in`.
  - Chép `src/episodes/<slug>/*` và `public/<slug>/*` vào `films/whatif-<slug>/` (thư mục giao hiện có).
  - Chép `out/<slug>/<slug>-raw.mp4` vào `out/`.
  - Ghi `film.json` (`engine`, `slug`, `fps`).
  - Không xoá chỗ cũ (FR-022).
- **Check**: dựng lại bằng lệnh xưởng phải ra cùng `total` khung; ảnh giữa mỗi shot so với bản đã giao có SSIM ≥ 0,98 (SC-004).
- **Lưu ý**: `films/whatif-snowed-in/whatif-snowed-in.mp4` là bản app đang dùng (v4). Chuyển phim không được ghi vào tệp đó (R6).
