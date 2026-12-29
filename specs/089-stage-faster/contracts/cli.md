# Lệnh

| Lệnh | Đổi gì |
|---|---|
| `remotion new <phim> --look stage` | `film.json`: 25 fps, `samples: 16` |
| `remotion stage <phim> [S…]` | tự soi bối cảnh trước, vẽ gối nhau, in dòng thời gian; mã 1 khi bối cảnh có lỗi chặn hoặc phần đầu chưa duyệt |
| `remotion stage <phim> [S…] --draft` | như trên, không chờ duyệt phần đầu |
| `remotion stage <phim> [S…] --probe` | chỉ soi bối cảnh; 0 sạch hoặc chỉ nhắc, 1 có lỗi chặn, 3 không có Blender hoặc GPU |
| `design build <phim>` | không đòi cảnh đã vẽ; bảng dùng cảnh chưa vẽ bị bỏ qua, mã 1, nêu tên |
| `qc except <phim> <nơi> set_sky\|set_dark\|set_burnt --reason …` | miễn, chỉ chủ xưởng |

Dòng cuối của một lượt vẽ: `✓ 12 scenes … in 310 s · 640 pictures, 0.48 s each · figures 205 s, Blender 290 s (sets 24 s)`.
