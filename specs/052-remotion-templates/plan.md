# Implementation Plan: lưu một phim Remotion thành template

**Branch**: `052-remotion-templates` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

Mức Nhẹ: không có `research.md`, `contracts/`; dữ liệu ghi gọn ở mục "Template trên đĩa".

## Summary

Thêm `tools/remotion/templates.py` và ba lệnh: `remotion template save <phim> <tên> [--force]`, `remotion template list`, `remotion new <phim> --template <tên>`. Template nằm ở `my-styles/<tên>/` (người dùng chọn), có `style.json` với `source: "remotion-template"`, `STYLE.md` (trang mô tả) và `styleframe.jpg` (ghép ảnh xem trước), nên app hiện nó như mọi phong cách riêng; phần khuôn phim nằm trong `my-styles/<tên>/remotion/`. Kit không đổi.

## Technical Context

**Language/Version**: Python 3 (stdlib), ffmpeg cho ảnh xem trước
**Primary Dependencies**: `tools/remotion/film.py` (`ROOT`, `SLUG`, `RmError`), `tools/remotion/uses.py` (`uses()`: shot nào dùng tên nào)
**Storage**: tệp trong `my-styles/<tên>/`
**Testing**: unittest trong `tests/remotion/test_templates.py`, phim giả dựng trong thư mục tạm (`STUDIO_ROOT` không cần: đổi `F.ROOT` trong test)
**Target Platform**: WSL/Linux, macOS
**Project Type**: CLI của xưởng
**Performance Goals**: lưu ≤ 1 phút (SC-001); chỉ cắt ≤ 12 khung bằng ffmpeg
**Constraints**: không chép tệp phương tiện của phim (FR-003); ảnh xem trước ≤ 12 ảnh 480 px (không phải media nặng)

## Constitution Check

- I/IX: phần mềm của xưởng → spec-kit; template không phải spec cho từng phim. Đạt.
- II: không có chỗ mơ hồ cần hỏi; vị trí `my-styles/` do người dùng chọn. Đạt.
- IV: test tự động + chạy thật trên `whatif-ngu-ho` và dựng thử phim mới (GPU stills, không tốn credit). Đạt.
- V: một module, không lớp trừu tượng. Đạt.
- VI: không đụng `lib/`, không đụng `tools/remotion/kit/` (FR-008). Đạt.
- VII: hình vẫn do code của xưởng/Claude sinh ra. Đạt.
- Bản quyền: template chỉ chứa code và thiết lập của chính xưởng; không mang giọng/nhạc (FR-003). Đạt.

## Template trên đĩa

```text
my-styles/<tên>/
  style.json         {slug, en, line, source: "remotion-template", engine: "remotion", method, film, created, updated}
  STYLE.md           trang mô tả tự sinh (tiếng Việt), bảng phần vẽ riêng + ảnh xem trước (app hiện trang này)
  styleframe.jpg     ghép ≤ 12 ảnh xem trước (ảnh đại diện trong app)
  remotion/template.json   {name, source, saved, method, parts:[{name, kind}], voice:{engine, model, id}, moods:[…], chapters:n, preview:[{shot, names, file}], warnings:[…]}
  remotion/film.json       {engine, fps, method?}  (không có slug)
  remotion/episode/index.tsx    look của phim (chép nguyên)
  remotion/episode/parts.tsx    phần vẽ riêng (chép nguyên, nếu có)
  remotion/episode/episode.json chỉ id, accent, voice, gaps, sound, fx, chapters[{id, beat, title, mood}]
  remotion/preview/S<n>.jpg     ≤ 12 khung 480 px, cắt từ master giữa shot đầu tiên dùng mỗi phần
```

`my-styles/<tên>/` đã có mà `style.json` không có `source: "remotion-template"` → luôn từ chối (FR-010). `list` chỉ lấy thư mục có `remotion/template.json`.

Loại phần (`kind`) đoán từ dòng `export const X: <kiểu> =`: `React.FC` → `component`, `Look` → `look`, giá trị là hàm mũi tên → `helper`, còn lại `value`. Ảnh xem trước chỉ cho `component` và `look`.

Master: `out/<slug>-final.mp4`, rồi `<phim>.mp4` ở gốc phim, rồi `out/<slug>-raw.mp4`. Không có master (bộ dàn nhân vật và bối cảnh): ảnh tĩnh của `remotion build` (`out/.stills/S<n>.png`).

Mở phim mới: chép `tools/remotion/template/episode/` (timeline 2 shot, `shots.tsx` khởi đầu), đè `index.tsx`, `parts.tsx`, `episode.json` của template, đặt `slug`; `film.json` = template + `slug`.

## Project Structure

```text
tools/remotion/templates.py     save, list_, new_from, _parts, _preview, _sheet
tools/remotion/cli.py           lệnh template save|list, new --template
tests/remotion/test_templates.py
tools/remotion/CLAUDE.md        một dòng lệnh + mô tả
.claude/skills/film-make/SKILL.md  một dòng ở mục What If Remotion (FR-009)
my-styles/README.md             thêm mục template Remotion và một dòng bảng
my-styles/whatif-ngu-ho/        template thật lưu từ phim ngủ hộ
```

## Complexity Tracking

Không có.
