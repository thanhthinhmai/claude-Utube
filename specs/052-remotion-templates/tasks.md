# Tasks: lưu một phim Remotion thành template

**Input**: `specs/052-remotion-templates/` (spec.md, plan.md)

Mức Nhẹ: một story (US1), có test (SC-003 đòi kiểm bằng test).

## Phase 1: User Story 1 - Lưu phim thành template rồi mở phim mới từ nó (P1)

**Goal**: `remotion template save|list` và `remotion new --template`.

**Independent Test**: phim giả có `parts.tsx` và master → save → list → new → phim mới có đủ tệp, không có tệp cấm; lưu `whatif-ngu-ho` thật rồi dựng thử phim mới.

### Tests

- [X] T001 [US1] `tests/remotion/test_templates.py`: phim giả (episode.json đủ khoá như ngủ hộ, `parts.tsx` có component, Look, helper, hằng; `shots.tsx` dùng vài phần; master tạo bằng ffmpeg; `public/voice.wav`, `words.json`, `selfcheck.json`) → `save` tạo đúng cây tệp của plan (`my-styles/<tên>/style.json` có `source: remotion-template`, `STYLE.md`, `styleframe.jpg`, `remotion/…`); `episode.json` chỉ có khoá cho phép, chương không có `s`/`e`; không có `.wav`, `.mp4`, `shots.tsx`, `timeline.json`, `words.json`, `selfcheck.json` (SC-003); `template.json → parts` đếm khớp số export (SC-001); có `preview/S*.jpg` cho component/Look, ghi đúng shot đầu tiên.
- [X] T002 [US1] Cùng tệp: tên trùng → từ chối, `force=True` → ghi đè; tên trùng một phong cách học được → từ chối kể cả `force` và phong cách đó không đổi (FR-010); phim không Remotion → từ chối; không có `parts.tsx` → lưu được, `parts == []`; không master → không có preview, có cảnh báo; `staticFile(` trong `parts.tsx` → cảnh báo; phim gốc không đổi (md5 trước/sau, FR-007).
- [X] T003 [US1] Cùng tệp: `new_from` → phim mới có `film.json` với `method` và `slug` mới, `index.tsx`/`parts.tsx` giống template, `episode.json` có `slug` mới, `timeline.json` và `shots.tsx` khởi đầu; template không đổi; template không có → từ chối kèm danh sách; phim đã có → từ chối. `list_` trả tên, phim gốc, ngày, số phần. CLI `remotion template save|list` và `new --template` gọi đúng.

### Implementation

- [X] T004 [US1] `tools/remotion/templates.py`: `STYLES()` (`F.ROOT / "my-styles"`), `_parts(src)`, `_master(d, slug)`, `_preview(...)` (ffmpeg, ≤ 12 khung 480 px, nhóm tên theo shot), `_sheet(...)` (ffmpeg xstack → `styleframe.jpg`), `save(film, name, force)`, `_write_md(...)`, `list_()`, `new_from(film, name)`.
- [X] T005 [US1] `tools/remotion/cli.py`: `template save <phim> <tên> [--force]`, `template list`, `new … --template <tên>` (loại trừ với `--from`).
- [X] T006 [US1] `tools/remotion/CLAUDE.md`, `.claude/skills/film-make/SKILL.md` (FR-009), `my-styles/README.md` (mục template Remotion).

## Phase 2: Polish

- [ ] T007 Chạy `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh`, `sh tests/ui/run.sh`, `sh tests/render/run.sh`.
- [X] T008 Chạy thật: `remotion template save whatif-ngu-ho whatif-ngu-ho` (đo giờ, SC-001), xem ảnh xem trước; `remotion new tpl-check --template whatif-ngu-ho`, thêm một shot dùng một phần vẽ riêng, `remotion build tpl-check` (SC-002), rồi xoá phim thử. Ghi kết quả vào `quickstart.md`.

## Dependencies

T001–T003 viết trước (đỏ) → T004 → T005 → T006 → T007 → T008. Cùng tệp nên tuần tự.

## Phase 3: Bổ sung

- [X] T009 [US1] `tools/remotion/templates.py`: phim chưa có master (bộ dàn) lấy ảnh xem trước từ `out/.stills/S<n>.png` của `remotion build`; shot thiếu ảnh tĩnh thì cảnh báo. Test `PackTest` trong `tests/remotion/test_templates.py`.
