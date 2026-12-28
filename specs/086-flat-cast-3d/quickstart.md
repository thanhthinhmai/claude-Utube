# Quickstart: kiểm tính năng
1. `sh bin/studio remotion new thu-086` rồi viết một cảnh trong `episode/stage/S1.tsx`.
2. `sh bin/studio remotion stage thu-086 --check`: không lỗi; cố ý bỏ tay khỏi thùng thì báo `floating`.
3. `… stage thu-086 --draft` rồi `board build thu-086`: ảnh lật hiện đúng cảnh.
4. `… stage thu-086` rồi `remotion render thu-086`: video có cảnh; Board không mất duyệt.
5. Sửa một cảnh, chạy lại: chỉ cảnh đó dựng, cảnh khác giữ nguyên từng khung.
