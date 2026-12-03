# Quickstart: 051

## Test
- `sh tests/remotion/run.sh`: có `test_qc_incremental` (của 050 và các bài mới của 051).
- `sh tests/filmcheck/run.sh`, `sh tests/run.sh`.

## Đo thật (SC-002), trên whatif-ngu-ho
1. Chạy `qc shots whatif-ngu-ho` ở chế độ video, để có số đo gốc video.
2. Thêm một dòng chú thích vào S20, rồi chạy `qc shots` ở chế độ still. Lượt này đo cả phim lần đầu.
3. Chạy `selfcheck --init`, `selfcheck --pass S20`, rồi `remotion fix whatif-ngu-ho S20`.
4. `time sh bin/studio qc shots whatif-ngu-ho`. Kỳ vọng: `incremental: 3 shots redrawn (S19, S20, S21)` và ≤ 1,5 phút.
5. Gỡ chú thích, rồi chạy `selfcheck` và `fix S20` lại để phim về như lúc giao.

## Kết quả đo (2026-12-03, whatif-ngu-ho, RTX 5060)

| Bước | Kết quả |
|---|---|
| Tệp `frames.json` cũ của 050 | đọc được, chuyển sang `frames-video.json`; qc không đổi gì: 7 s (FR-006) |
| Sửa S20, qc trước fix (still, đã có số đo still) | đo lại S19–S21, dùng lại 237 |
| **Fix S20 rồi qc (video), sau lượt still** | **24 s**: đo lại 3 shot, gán nhãn lại 3 (SC-002 đạt, mục tiêu ≤ 90 s; trước 051: 288 s) |
| Hoàn lại S20, fix, qc (video) | 20 s; phim về đúng code đã giao |

Hai điều chỉ thấy khi đo thật, đã sửa:
- Khung cắt từ video khác khung vẽ từng byte, nên cần bản sao ảnh theo chế độ.
- Nhãn có khoá theo chế độ, nên cần `label_base`.
