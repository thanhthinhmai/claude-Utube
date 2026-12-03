# Quickstart: kiểm chứng 052

```bash
sh tests/remotion/run.sh     # có test_templates.py
sh bin/studio remotion template save whatif-ngu-ho whatif-ngu-ho
sh bin/studio remotion template list
sh bin/studio remotion new tpl-check --template whatif-ngu-ho
sh bin/studio remotion build tpl-check
```

## Kết quả (2026-12-03)

| Tiêu chí | Kết quả | Cách đo |
|---|---|---|
| SC-001 lưu ≤ 1 phút, liệt kê đủ phần | **Đạt (thật)**: `whatif-ngu-ho` lưu trong **1,6 s**; 25/25 export của `parts.tsx` (18 hình hoặc trang phục, 4 hằng, 3 hàm phụ, 1 xuất lại), 11 ảnh xem trước, 15 chương, 324 KB | `time … template save`, `test_save_keeps_the_frame_of_the_film_only` |
| SC-002 phim mới dựng được, dùng được phần vẽ riêng | **Đạt (thật)**: `tpl-check` mở từ template, S1 vẽ `SisRoom` + `Teddy` + `BigClock`; `remotion build`: `types: ok`, 2 ảnh trên GPU trong 12,6 s. Phim thử đã xoá | `remotion build tpl-check`, xem `out/.stills/S1.png` |
| SC-003 không mang âm thanh, video, kịch bản, mã shot | **Đạt**: test kiểm không có `.wav`, `.mp4`, `shots.tsx`, `timeline.json`, `words.json`, `selfcheck.json`; `episode.json` chỉ có khoá cho phép | `test_save_keeps_the_frame_of_the_film_only` |
| SC-004 test cũ vẫn đạt | xem `tasks.md` T007 | 7 bộ test |

Ghi chú: ảnh xem trước cắt giữa shot đầu tiên mà code của shot có dùng phần đó; phần xuất hiện muộn trong shot có thể chưa thấy ở giữa shot (ngủ hộ: `MO` ở S50).
