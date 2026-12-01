# API and app contract: 045

Mẫu giống Cast (specs/034) và Animatic (specs/035). Mọi endpoint kiểm chủ phim như cũ (`gate.py`).

## Film page block
`GET /api/films/<id>` → thêm:
- `board`: `null` cho phim không phải AE hoặc khi điểm tắt; còn lại là
  `{state, skip, round, shots: [{id, still, stale, checked, block: n, remind: n, items: {...}}], notes, notes_base, open_notes, fingerprint}`
- `animatic.motion`: `{mean, still_pct, shot_median, weak, weak_pct, pass, failed[], shots{S#:{mean, weak, hint}}, stale, exempt}`
- `motion_card`: bốn số mới nhất (tầng 4, nếu không có thì Animatic) kèm nguồn và số mẫu của phong cách (`my-styles/<s>/motion.json`), để so cạnh nhau

## Board actions
| Method | Path | Body | Ghi chú |
|---|---|---|---|
| POST | `/api/films/<id>/board/notes` | `{shot, text, x, y, base}` | ghim ghi chú (409 khi base lệch) |
| DELETE | `/api/films/<id>/board/notes/<nid>` | `{base}` | |
| POST | `/api/films/<id>/board/notes/send` | – | "Send notes to Claude": tạo việc `board-fix` (như cast) |
| POST | `/api/films/<id>/board/approve` | `{fingerprint}` | chỉ chủ xưởng; 409 khi fingerprint lệch hoặc còn lỗi chặn |
| POST | `/api/films/<id>/motion/except` | `{reason}` | chỉ chủ xưởng; miễn cổng chuyển động |

## Review
`reviews.POINT_KINDS` thêm `"board"`; `KINDS["board"] = "board review"`. Tạo review `board` thì đóng lượt ghi chú cũ (giống cast). Runner (`agent.py`) thêm bước `board` vào thứ tự phim AE: `board build` → `board check` (Claude) → sửa → `review board`. Việc `board-fix` mang ghi chú vào phiên Claude.

## UI (app.js)
- Panel **Board** giữa Camera và Voice: lưới ảnh theo shot, mỗi ảnh có huy hiệu chặn/nhắc, bấm vào thì mở bản chấm 11 mục (điểm lỗi vẽ trên ảnh), ghim ghi chú, nút "Send notes to Claude", nút "Approve" (tắt khi còn lỗi chặn).
- **Animatic**: thêm cột "Motion" (mean shot, tô đỏ shot yếu, gợi ý khi rê chuột) và dải bốn số trên đầu. Nút gửi duyệt tắt khi trượt và chưa miễn, kèm nút "Waive (owner)".
- **Trang phim**: thẻ bốn số (đạt ✓ / trượt ✗) và số của mẫu bên cạnh.
