# Học phong cách của một kênh mới

Cách cho xưởng học hình và tiếng của một kênh YouTube, hai lần bạn duyệt trên đường, và cách dựng hồ sơ kênh để làm phim cho kênh đó.

## Xưởng học bằng đo, không bằng cảm nhận

Xưởng xem đủ mọi khung hình của các video mẫu và đo bằng công cụ: cỡ cảnh, góc máy, độ nét, độ sâu, màu, nhịp cắt, chuyển động máy quay, chuyển cảnh, âm thanh. Kết luận nào cũng kèm con số hoặc khung hình làm bằng chứng. Kết quả lưu vào `my-styles/<tên>/` theo khung 11 mục, dùng được như phong cách có sẵn.

Video mẫu chỉ dùng để học nội bộ: không đăng lại, không gửi đi, không đưa vào git. Phim làm ra chỉ lấy **phong cách**; câu chuyện, nhân vật, giọng và nhạc là của mình, không nêu tên kênh mẫu.

## Cách 1: trong app

1. Mở **Learn a style**.
2. Chọn **From a YouTube channel** và dán địa chỉ kênh, chọn số video gần nhất; hoặc chọn **From my own videos** và tải tệp lên.
3. Đánh dấu ô xác nhận quyền dùng video, bấm **Learn the style**. Tốn 1 lượt học.
4. Theo dõi ở trang việc. Việc dừng **hai lần** để bạn duyệt:
   - **Lần 1: bản phong cách** (`STYLE.md` và bằng chứng). Đọc xem các luật có đúng với kênh không.
   - **Lần 2: khung chứng minh**: một khung hình vẽ bằng code theo phong cách vừa viết, đặt cạnh khung của video mẫu.
5. Duyệt xong, phong cách hiện ở **My styles**. Video mẫu được xoá khi việc kết thúc, chỉ giữ số đo và vài khung bằng chứng.

## Cách 2: nói với Claude

Nói, ví dụ: "Học phong cách kênh https://www.youtube.com/@ten-kenh, 12 video, tên bộ ten-kenh." Claude chạy skill style-learn:

| Bước | Việc | Lệnh chính |
|---|---|---|
| 0 | Hỏi một lần những gì còn thiếu (nguồn, số video, tên bộ) | — |
| 1 | Tải và đo mọi khung, chép lời | `sh bin/studio learn fetch`, `learn measure`, `learn transcribe` |
| 1b | Tách cảnh, gán nhãn cỡ cảnh và góc máy hai lượt độc lập | `learn shots`, `learn label` |
| 1b' | Học sâu: cả video, độ sâu, bảng màu, nhịp | `learn depth`, `learn palette`, `learn beats` |
| 1c | Tay nghề theo thời gian: máy quay, cử động, chuyển cảnh, âm thanh | `learn camera`, `learn motion` |
| 2–4 | Báo nhanh hồ sơ đo, 3 agent phân tích song song, kiểm chéo | `learn summary` |
| 5–6 | Viết bản phong cách → **dừng duyệt lần 1** | — |
| 7–8 | Vẽ khung chứng minh → **dừng duyệt lần 2** | — |
| 9 | Lưu vào `my-styles/<tên>/` | `learn save` |
| 10 | Hỏi giữ hay xoá video mẫu | `learn clean` |

Lần đầu trên máy cần cài công cụ học: `sh bin/studio deps learn --extra` (thêm `--depth` để đo độ sâu).

Khi app đang chạy, việc học trong chat cũng hiện ở trang **Jobs** và bạn duyệt hai lần trên app.

## Dựng hồ sơ kênh để làm phim

Phong cách là "nhìn như thế nào". **Kênh** là "làm phim cho ai, về gì": đề tài, khán giả, ngôn ngữ, độ dài, giọng, luật riêng, bài học sau mỗi phim.

1. Mở **Channels** › tạo kênh mới. Điền đề tài, khán giả, ngôn ngữ, độ dài mặc định, phong cách vừa học. Trong chat: `sh bin/studio channel new`.
2. Đặt giọng người kể (và giọng cho các vai) ở mục **Voice** của kênh.
3. Thêm vài **kênh tham chiếu** để xưởng so số liệu YouTube khi chọn đề.
4. **Chọn đề**: dán các ý tưởng, bấm chấm điểm (Claude chấm độ hợp kênh, xưởng đo số liệu YouTube; cần khoá YouTube Data API ở Settings). Trong chat: `sh bin/studio topics score`.
5. Từ đề đứng đầu, bấm **Make a film from #1**. Phim sẽ dùng phong cách, độ dài, giọng, luật và bài học của kênh.

Sau mỗi phim, xưởng đề xuất **bài học** (điều cần giữ hoặc tránh). Duyệt bài học ở trang kênh để phim sau tự áp dụng.

## Đọc tiếp

- [Làm một video](05-lam-mot-video.md)
