# Research (2026-12-29)

**R1. Vẽ người cùng lúc với Blender.** Đo S5 + S22 (hai Blender, 16 mẫu, 103 khung) và S10 + S41 (169 khung lớp người):

| | Riêng | Cùng lúc |
|---|---|---|
| Blender, mỗi khung của một tiến trình | 0,77 s | 0,94 s |
| Lớp người, mỗi khung | 0,39 s | 0,48 s |

Quyết định: gối nhau trong cùng một nơi, chung một khoá GPU. Đã bỏ: gối giữa hai phim (tranh GPU, phá thứ tự khoá); ba Blender (thiếu RAM Windows, đã từng làm máy treo 2026-12-28).

**R2. Không sửa `stage.py`.** `look_key` băm nguyên tệp `stage.py`, `entry.py`, `diorama.py`; sửa một chữ là mọi cảnh cũ phải vẽ lại khi chạy `stage`. Quyết định: script bọc `lane.py`, thay `open` trong module `stage` bằng bản chờ `READY`. Đã bỏ: chép vòng lặp chính (hai bản lệch nhau dần); mở Blender riêng cho từng nhóm cảnh (nạp lại bối cảnh 10–29 s mỗi lần).

**R3. Nạp bối cảnh.** Các cảnh cùng nơi và giờ đã được gom trước đợt này; mỗi Blender nạp một lần trong một lệnh. Phần còn lại là số lệnh: trong app mỗi lệnh khoảng 400 ảnh. Quyết định: giữ cách gom, thêm bài kiểm, và ghi thời gian nạp để thấy.

**R4. Giới hạn 60 phút.** Worker đã trừ giờ chờ Blender (specs/087). Việc hỏng ngày 2026-12-29 là do giờ Claude viết phim dài. Quyết định: theo độ dài phim, có trần; luật 30 phút im lặng giữ nguyên.

**R5. Lộ trời.** Trời qua cửa sổ, cửa ra vào là đúng; trời trên đầu tường trong phòng là lỗi. Quyết định: chỉ xét khi điểm máy nhìn nằm trong phòng (tia ngang bị chặn gần như mọi phía), và chỉ tính vùng trời chạm mép trên ảnh. Ngưỡng lấy từ 9 bối cảnh của "Bánh cô Ba" và bộ lỗi cố ý.
