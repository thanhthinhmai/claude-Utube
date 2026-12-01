# Implementation Plan: Remotion, dạng thứ hai của bộ máy trang web

**Branch**: `044-remotion-engine` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/044-remotion-engine/spec.md`

## Summary

Đưa bộ dựng Remotion (đang ở `films/whatif-dark/wi-studio`, ngoài git) vào xưởng ở `tools/remotion/` theo khuôn `tools/ae/`:
- `tools/remotion/kit/`: bộ dựng chung, chép từ `wi-studio/src/engine/`.
- `tools/remotion/wi/`: các bước What If, chuyển nguyên từ `wi-skill/scripts/`.
- `tools/remotion/cli.py`: lệnh `sh bin/studio remotion new|build|fix|render|status|uses`.

Mỗi phim Remotion là `films/<tên>/` với `film.json → engine: "remotion"`. Phim chỉ giữ phần riêng của nó:
- tệp tập: `index.tsx`, `shots.tsx`, `timeline.json`, `episode.json`, `words.json`;
- `public/` (giọng, nhạc, tiếng);
- `out/`.

Khi chạy lệnh, xưởng dựng một **thư mục sân khấu** `films/<tên>/.rm/` toàn liên kết mềm, đúng bố cục mà wi-studio và các script What If chờ:

| Liên kết trong `.rm/` | Trỏ tới |
|---|---|
| `src/engine` | `tools/remotion/kit` |
| `src/episodes/<slug>` | phim |
| `public/<slug>` | `public` của phim |
| `out/<slug>` | `out` của phim |
| `library` | thư viện tiếng chung |
| `node_modules` | gói Remotion đã ghim |

Nhờ vậy script và tệp tập chạy không sửa một dòng (Q3 = A). Webpack bundle với `resolve.symlinks = false`.

Dựng hình:
- Đi qua `@remotion/renderer` trên Chrome GPU (`tools/render/chrome-gpu.sh`). Rơi về software thì dừng.
- `fix` chỉ dựng các khoảng khung của shot nêu tên (lấy từ `timeline.json`), rồi ghép theo khung bằng `tools/ae/splice.py` (đã dùng cho `ae fix`).
- Master ghi ra tệp mới. Bản trên app chỉ đổi qua `film replace`.

Phần còn lại nối vào chỗ sẵn có: `ENGINES`, `qc` theo tầng, `shots.json`, `notes` / Fix with Claude, `agent.py` của việc online, bộ cài desktop. Cuối cùng chuyển hai phim mẫu `snowed-in` và `draw-real` sang dạng mới.

## Technical Context

**Language/Version**:
- TypeScript 5.8.2 và React 19.0.0 (bộ dựng, tệp tập)
- Node 22 (bộ cài desktop đã đóng sẵn node 22.12.0)
- Python 3 (cli, các bước What If, qc)
- POSIX sh (`bin/studio`)

**Primary Dependencies**:
- Remotion 4.0.530: `remotion`, `@remotion/bundler`, `@remotion/renderer`, `@remotion/cli`, `@remotion/fonts`, `@remotion/google-fonts`. Ghim chính xác, bản 4.x (FR-025).
- ffmpeg/ffprobe (đã có trong xưởng)
- `tools/ae/splice.py`, `tools/filmcheck/*`, `tools/render/chrome-gpu.sh` + `probe.mjs`

**Storage**:
- Tệp trong `films/<tên>/`: `film.json`, `timeline.json`, `out/`, `.rm/` (sân khấu, có thể xoá), `out/.prev/` (một bản trước).
- Bộ đếm lượt dựng online: `$STUDIO_DATA/remotion/renders-YYYY-MM.json`.

**Testing**:
- `sh tests/remotion/run.sh` (pytest + một tập mẫu 2 shot, dựng ¼ cỡ, không mạng, không tốn tiền)
- Cộng năm bộ sẵn có: `tests/run.sh`, `tests/filmcheck/run.sh`, `tests/ae/run.sh`, `tests/ui/run.sh`, `tests/render/run.sh`

**Target Platform**:
- Linux/WSL2 có WSLg (GPU), macOS (app desktop), Windows qua WSL2 (app desktop)
- Runner online Linux

**Project Type**: công cụ CLI bên trong xưởng (Python + Node), nối vào API, app và runner sẵn có

**Performance Goals** (SC-001):
- Phim 2 phút: sửa 2 shot dưới 3 phút; dựng lại cả phim khoảng 9 phút.
- `build` (ảnh mẫu mỗi shot) dưới 60 s cho 48 shot.

**Constraints**:
- GPU bắt buộc. Software thì dừng, trừ khi máy đặt `config render software` hoặc là runner online (theo `probe.mjs`).
- Không sửa `lib/`.
- Không đưa tiếng Sonniss vào mô hình AI.
- Giọng ElevenLabs tốn tiền: `voice.py` giữ cổng `--yes` sẵn có của xưởng.
- Giấy phép: CREDITS và bộ đếm, không có cổng cho khách (FR-024).

**Scale/Scope**:
- 2 phim mẫu (48 shot và khoảng 20 shot)
- Bộ dựng khoảng 12 tệp TSX, 9 script What If

## Constitution Check

*GATE: phải đạt trước Phase 0, kiểm lại sau Phase 1.*

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | Đạt: spec có 3 câu làm rõ, mọi FR truy được tới task. |
| II. Không đoán | Đạt: giấy phép đã đọc ngày 2026-12-01; bố cục script đã đọc từ mã. |
| III. MVP theo story | Đạt: US1–US3 (P1) dùng được riêng trước US4–US6. |
| IV. Đo được | Đạt: SC-002 và SC-004 so khung và mã băm; SC-003 so mã băm tệp app. |
| V. Đơn giản | Đạt: sân khấu bằng liên kết thay vì viết lại script; dùng lại `splice.py`, `probe.mjs`, `chrome-gpu.sh`. |
| VI. Thư viện gốc | Đạt: không đụng `lib/`. |
| VII. Ba bộ máy | **Cần sửa hiến pháp 4.0.0 → 4.1.0** (cách A, người dùng đã duyệt): ghi Remotion là dạng thứ hai của bộ máy trang web; không trộn với AE; vẫn ba bộ máy. Task đầu tiên chạy `/speckit-constitution`. Remotion là gói npm, không phải phần mềm thương mại người dùng tự cài, nên xưởng được đóng gói nó (giấy phép miễn phí cho bản nội bộ ≤ 3 người, ghi ở CREDITS). |
| VIII. Học phong cách bằng đo | Không áp dụng (tính năng này không học phong cách). |
| IX. Không spec cho từng phim | Đạt: phim mẫu chỉ là dữ liệu kiểm bộ máy. |
| Bản quyền | Giữ thông báo MIT của wi-skill ("Copyright (c) 2026 FreshStack") trong CREDITS và `tools/remotion/LICENSE-wi`. Thêm dòng Remotion License. Tiếng thư viện `library/sfx` chỉ là tiếng tự làm hoặc CC0 của wi-skill: kiểm nguồn trước khi đưa vào git. |

**Kết quả**: đạt, với điều kiện sửa VII trước khi viết code.

**Kiểm lại sau Phase 1**: thiết kế không thêm bộ máy mới, không thêm dịch vụ mới. Bộ đếm chỉ là một tệp JSON trong `$STUDIO_DATA`. Vẫn đạt.

## Project Structure

### Documentation (this feature)

```text
specs/044-remotion-engine/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cli.md
├── checklists/requirements.md
└── tasks.md            # /speckit-tasks
```

### Source Code (repository root)

```text
tools/remotion/
├── package.json, package-lock.json   # Remotion 4.0.530 ghim chính xác (node_modules ngoài git)
├── tsconfig.json
├── kit/                 # = wi-studio/src/engine (+ sets/, ink.tsx, momroom…)
├── root/                # Root.tsx, index.ts mẫu cho sân khấu (đăng ký 1 tập)
├── wi/                  # = wi-skill/scripts, chép nguyên (wi.py, voice.py, plan.py, sfx.py, mixcheck.py, master.py, board.py, motiongrid.py, stills.mjs)
├── library/sfx/         # chỉ vào git nếu T041 xác nhận nguồn; không thì ở $STUDIO_DATA/remotion/sfx (R9)
├── template/            # tập mẫu 2 shot cho `remotion new`
├── LICENSE-wi           # MIT FreshStack
├── stage.py             # dựng films/<tên>/.rm/ bằng liên kết
├── render.mjs           # bundle + renderMedia/renderStill qua chrome-gpu.sh
├── film.py              # đọc film.json + timeline.json, khoảng khung theo shot
├── fixer.py             # fix: dựng khoảng khung, splice, remux tiếng, kiểm khung, .prev
├── uses.py              # shot nào dùng hàm nào của kit
├── counter.py           # đếm lượt dựng online theo tháng
├── cli.py               # new|build|fix|render|status|uses
└── CLAUDE.md
bin/studio               # + cmd_remotion, deps remotion
tools/ae/film.py         # ENGINES += "remotion"
tools/filmcheck/         # tiers.shot_ids, qc, shotsexport đọc timeline.json
tools/runner/agent.py    # prompt cho phim remotion, fix_prompt
tools/studio/studio/api_online.py   # engine Literal += "remotion"
desktop/core-build/      # đóng tools/remotion/node_modules; credits-check
tests/remotion/          # run.sh + test_*.py + mẫu
.claude/skills/film-make/SKILL.md   # mục "Phim Remotion"
CREDITS, CLAUDE.md, tools/CLAUDE.md
```

**Structure Decision**: một dự án đơn. Bộ máy mới là thư mục anh em với `tools/ae/`. Phim nằm ở `films/<tên>/`.

## Complexity Tracking

| Điểm | Vì sao cần | Cách đơn giản hơn bị loại vì |
|---|---|---|
| Thư mục sân khấu `.rm/` bằng liên kết mềm | Giữ script What If và tệp tập không đổi (Q3 = A), phim vẫn ở `films/<tên>/` | Sửa đường dẫn trong 9 script trái Q3. Chép kit vào mỗi phim thì mất "một bản chung" (FR-002). |
| `node_modules` khoảng 880 MB trong bộ cài | FR-023, SC-008: dựng được trên máy sạch | Tải lúc chạy thì cần mạng và khác bản ghim. |
