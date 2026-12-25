# Research (đo ngày 2026-12-25, RTX 5060, phim coin-flip-ff)

## R1. Tốc độ
Khung rời rạc của phim, gồm vẽ SVG, chép sang Windows, vẽ và cắt ảnh:

| Lô (PNG không mất dữ liệu) | fframes | Remotion | Lần |
|---|---|---|---|
| 195 ảnh, cỡ 0,2 (kiểu Board) | 3,3–3,7 s | 156,4 s | 42–47 |
| 25 bảng Design, cỡ đầy đủ | 4,1 s | 24,8 s | 6,1 |
| 6 ảnh bảng máy 3D, cỡ 0,5 (blink-dollar) | 1,8 s | 24,2 s | 13,5 |
| 10 ảnh phim, cỡ 0,5 (firefly / blink / ifn-full) | 1,0 / 1,0 / 1,4 s | 21,1 / 11,1 / 20,5 s | 21 / 11 / 15 |

PNG nén mặc định ở cỡ đầy đủ chậm (25 bảng 20,1 s); `compression_level` 1 còn 4,1 s. Chưa tính vài giây kiểm máy và đóng gói code khi code đổi.

Hình (SSIM với Remotion, 30 ảnh của ba phim): sau khi làm mờ 2 px thấp nhất 0,9970, trung vị từng phim ≥ 0,998; không làm mờ thấp nhất 0,9878.

## R2. Không dùng video nén để lấy ảnh
Dồn khung rời thành clip H.264 (cq 1) rồi cắt ảnh: SSIM trung vị 0,962, nhỏ nhất 0,828, 62/195 ảnh dưới 0,95. Nhìn bằng mắt thấy vỡ ở khán đài, tóc, chữ số. **Chọn**: PNG không nén mất dữ liệu; `studio-ff` đã có đường này cho một ảnh, mở rộng cho cả lô.

## R3. Cái gì đổi được sang SVG
| Phần | Kết quả |
|---|---|
| Design (coin-flip-ff) | 25/25 |
| Board (coin-flip-ff) | 12/12 ảnh thử |
| CamEdge (blink-dollar) | 1/1 ảnh thử |
| Cam (bảng máy 3D) | 0/3 lúc đầu (`<div>`, `<span>` mang chữ); đủ sau khi bộ đổi hiểu ô theo pixel và dòng chữ |
| CamData | Không phải hình: dữ liệu ghi ra console trong `useEffect`, Node chạy `useEffect` của component khi vẽ. Trùng hẳn bản Chrome ở blink-dollar (615 khung) và bright-life-cam-2m (2135 khung) |

## R4. Chương trình Windows
Đổi `main.rs` làm `src_hash` đổi, nên bản cũ bị coi là cũ. App desktop chỉ có tính năng này sau bản cài mới. Khi phát triển phải build vào thư mục Windows riêng (`fframes config --win-dir`) để không làm hỏng việc đang chạy.
