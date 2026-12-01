# Implementation Plan: Gói đăng cho phim Remotion

**Branch**: `046-remotion-publish` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)
**Mức**: Nhẹ (bỏ research.md, data-model.md, contracts/)

## Summary

Có hai việc, đều nằm trong `tools/filmcheck/publish.py`:

1. **Thumbnail của phim Remotion:** khi phim là Remotion (`rmfilm.is_remotion`) và không có `index.html`, dựng một trang tạm `publish/.raw/page/` gồm `index.html` và các khung `frame-<n>.png`. Mỗi khung cắt bằng ffmpeg từ video master tại giây `t` của tiêu đề. Rồi gọi `thumbs.mjs` như cũ trên trang tạm đó. `window.render(t)` của trang tạm chỉ đổi ảnh nền sang khung của `t`. Như vậy các bước vẽ chữ, đo chữ và đo tương phản của `thumbs.mjs` dùng lại nguyên, không sửa `thumbs.mjs` và không sửa `lib/`.
2. **Phụ đề:** thêm bước `_merge_short(cues)` trong `subtitle_cues`, chỉ cho phụ đề cắt từ lời đọc, không đụng phụ đề riêng của phim. Câu dưới `CUE_MIN` được gộp vào câu sau cùng dòng lời, không được thì vào câu trước, nếu chữ gộp qua được `wrap()` (2 dòng × 42) và độ dài ≤ `CUE_MAX`. Bước này chạy theo từng dòng lời, trước bước kéo dài 1 s hiện có.

## Technical Context

**Language/Version**: Python 3 (filmcheck), Node + Playwright qua `lib/lemo-opuscar/core/render/page.mjs` (chỉ gọi, không sửa)
**Primary Dependencies**: ffmpeg (cắt khung), `thumbs.mjs` hiện có
**Testing**: `sh tests/filmcheck/run.sh` (unittest), `sh tests/remotion/run.sh`, `sh tests/run.sh`
**Target Platform**: Linux/WSL2, macOS (như xưởng)
**Constraints**: phim trang web không đổi; luật kiểm phụ đề không đổi; không sửa `lib/`, `tools/remotion/kit/`
**Scale/Scope**: 1 tệp code chính, 2 tệp test

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | Có spec 046, mức Nhẹ ✓ |
| II. Không đoán | Không còn chỗ cần làm rõ; giả định ghi trong spec ✓ |
| IV. Đo được | SC-001..004 đo trên `whatif-new-school` và bằng test ✓ |
| V. Đơn giản | Dùng lại `thumbs.mjs` qua trang tạm, không viết bộ vẽ thứ hai ✓ |
| VI. Thư viện gốc giữ nguyên | Chỉ gọi `page.mjs` như hiện nay ✓ |
| VII. Ba bộ máy | Remotion là dạng của bộ máy trang web; gói đăng dùng chung luật ✓ |

## Project Structure

```text
tools/filmcheck/publish.py      # _remotion_page(), nhánh Remotion trong render_thumbs, _merge_short trong subtitle_cues
tests/filmcheck/test_publish.py # gộp câu ngắn; câu không gộp được vẫn ngắn; trang tạm của phim Remotion
tests/remotion/test_qc.py       # publish của phim Remotion mẫu dựng trang tạm từ master (không cần lib nếu thiếu: skip)
```

## Thiết kế chi tiết

**Trang tạm** (`publish/.raw/page/index.html`):

- Có `<img id=f>` phủ kín khung theo `object-fit:cover`, kích thước bằng video. Nền màu đen.
- Có `<link>` Google Fonts "Bricolage Grotesque" 800 và `body{font-family:"Bricolage Grotesque",sans-serif}`.
- Chứa bảng `FR = {"<t>": "frame-<n>.png"}`. `window.render(t)` gán `src` cho ảnh theo `t` gần nhất, rồi chờ ảnh giải mã xong.
- `window.READY = true` sau khi `document.fonts.ready` và ảnh đầu tiên đã tải, hoặc sau tối đa 8 s, để máy không có mạng vẫn chạy được.
- `thumbs.mjs` gọi `window.render(t)` mà không `await`. Vì vậy các khung được nạp sẵn vào `Image()` lúc khởi động, rồi `render` chỉ đổi `src` sang ảnh đã có trong bộ nhớ đệm, và ảnh hiện ngay.
- `t` vượt độ dài phim: ffmpeg cắt tại `min(t, dur − 1/fps)`.

**Gộp câu** (`_merge_short`, trong từng dòng lời):

```
lặp tới khi không đổi:
  với mỗi câu c có end − start < CUE_MIN:
    thử gộp với câu sau trong cùng dòng, rồi câu trước:
      chữ = nối hai câu; nếu wrap(chữ) không None và (end mới − start mới) ≤ CUE_MAX → thay hai câu bằng câu gộp
```

Phải đo độ dài câu tới lúc câu sau bắt đầu, giống bước kéo dài hiện có, nên `end` dùng `max(c.end, start của câu sau)`. Sau bước gộp, bước kéo dài 1 s và chặn đè câu sau vẫn chạy như cũ.

## Complexity Tracking

Không có vi phạm.
