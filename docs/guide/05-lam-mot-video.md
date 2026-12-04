# Làm một video

Từ ý tưởng tới video giao được: chọn bộ máy, các bước chung, làm trong app hay trong chat, và những gì xưởng kiểm trước khi giao.

## Chọn bộ máy

| Muốn làm | Chọn | Cách mở phim |
|---|---|---|
| Tập What If (ngắn 15–25 s, hoặc dài 7–10 phút) | Remotion | `sh bin/studio remotion new <phim> --whatif` |
| Phim giống một phim đã làm | Remotion theo template | `sh bin/studio remotion new <phim> --template <tên>` |
| Phim giải thích theo phong cách thư viện hoặc phong cách đã học | Trang web | Claude làm theo thư viện, không cần lệnh mở |
| Phim nhân vật có cận mặt, thoại, cảnh 3D | After Effects + Blender | `sh bin/studio ae new <phim>` |

Không chắc thì nói với Claude đề tài và độ dài; Claude đề xuất bộ máy.

## Các bước chung

Mọi phim đi qua cùng một chuỗi. Mỗi bước có cổng kiểm; cổng chưa qua thì bước sau không chạy.

| Bước | Ra cái gì | Kiểm gì |
|---|---|---|
| 1. Brief và Treatment | Đề, khán giả, độ dài, giọng điệu | Bạn duyệt treatment (nếu bật) |
| 2. Script | `SCRIPT.md` hoặc `episode.json` | `sh bin/studio script check` chấm theo luật; một biên tập viên độc lập đọc lại |
| 3. Voice | Giọng đọc và mốc thời gian từng từ | Độ dài, tốc độ, khoảng lặng |
| 4. Shot list | Bảng shot: cỡ cảnh, góc máy, thời lượng | `sh bin/studio qc plan`: nhịp cắt, không hai shot liền nhau trùng cỡ và góc |
| 5. Storyboard | Ảnh khung chính mỗi shot | Tự soi từng shot; `qc shots` bắt khung trống, tối, phẳng |
| 6. Dựng hình | Video nháp trên GPU | Chuyển động, shot đứng yên, liền mạch qua các cắt |
| 7. Âm thanh | Tiếng hành động, nền, nhạc | Giọng to hơn tiếng và nhạc ít nhất 3 dB |
| 8. Master và giao | Bản cuối −14 LUFS, gói đăng YouTube | `sh bin/studio qc`, `sh bin/studio publish` |

Dựng hình luôn chạy trên GPU. Nếu máy rơi về chế độ phần mềm, lệnh dừng và báo, không âm thầm dựng chậm.

## Làm trong app

1. **New film**: chọn kênh (nếu có) hoặc phong cách, viết ý tưởng một hai câu, chọn độ dài. Có thể bật "review the treatment" để duyệt hướng đi trước khi viết.
2. Theo dõi ở trang việc; duyệt ở các điểm việc dừng lại.
3. Phim xong hiện ở **Films**. Xem, ghi chú từng shot, bấm **Fix with Claude** để sửa (xem bài [Dùng app](03-dung-app.md)).
4. Tải **gói đăng** (tiêu đề, mô tả, thẻ, thumbnail, phụ đề) ở trang phim.

## Làm trong chat

Nói với Claude: đề tài, độ dài, ngôn ngữ, kênh hoặc phong cách hoặc template. Ví dụ: "Làm tập What If 20 giây tiếng Việt: nếu bạn ngủ một giấc 100 năm."

Claude mở việc, chạy từng bước, chỉ dừng hỏi khi tốn credit ElevenLabs, khi cần bạn chọn, hoặc trước khi giao. Mỗi phim có thư mục `films/<phim>/` với `HANDOFF.md` khi làm qua nhiều phiên.

## Sửa phim sau khi giao

- Trên app: **Shot notes** rồi **Fix with Claude**.
- Trong chat: "Sửa theo ghi chú phim <tên>". Claude đọc ghi chú (`sh bin/studio notes show <phim>`), chỉ dựng lại các shot có ghi chú, ghép theo khung, rồi hỏi bạn trước khi thay bản trên app (`sh bin/studio film replace`).

## Đọc tiếp

- [Video Remotion](06-video-remotion.md)
- [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md)
