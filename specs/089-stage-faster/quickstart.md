# Kiểm chứng

1. Bộ test: `sh tests/remotion/run.sh`, `sh tests/blender/run.sh`, `sh tests/online/run.sh`, `sh tests/filmcheck/run.sh`.
2. Trên **bản sao** của "Bánh cô Ba": `remotion stage <bản sao> --force` với `samples: 16`; đọc `out/stage/timing.json` (SC-001, SC-002).
3. `remotion stage <bản sao> --probe`: 9 bối cảnh không bị chặn; bộ lỗi cố ý bị bắt đủ (SC-004, SC-005).
4. Ghép video cạnh nhau với bản cũ, chủ xưởng xem (SC-003).
5. Mở phim cũ: `remotion stage <phim> --status` không có cảnh nào "old" (SC-007).

## Kết quả đo (2026-12-29, bản sao "Bánh cô Ba", 2860 khung, cùng máy)

| Cách | Tổng | Mỗi khung |
|---|---|---|
| Cũ (specs/087, 32 mẫu) | 2616 s | 0,91 s |
| Mới, từng nơi một lượt | 2024 s | 0,71 s |
| Mới, gộp nhiều nơi một lượt | 1585 s | 0,554 s |
| Mới, thêm làm sẵn người của lượt sau | **1457 s** | **0,51 s** |

- SC-001: 1457 / 2616 = 55,7 %. SC-002: 0,51 s.
- FR-005: S12 và S15 (114 khung) vẽ tuần tự bằng một Blender so với gối nhau: lệch trung bình 0,14–0,20/255, không điểm ảnh nào lệch quá 24, bằng mức lệch giữa hai lần vẽ giống nhau.
- SC-007: bản gốc của phim: 49/49 cảnh vẫn "full" với code mới.
- SC-003: chủ xưởng xem video cạnh nhau và duyệt hình 16 mẫu ngày 2026-12-29.
- Chưa chạy: việc thật của app với Blender thật sau khi gộp lượt (bài kiểm dùng Blender giả đã đạt). Ở app, phần làm sẵn cho lượt sau không có.
