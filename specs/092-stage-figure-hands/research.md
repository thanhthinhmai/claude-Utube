# Research

- **R1 Số ngón của mẫu**: khung video 1 và 2 cho thấy ngón cái và ba ngón, cả ở cảnh rộng lẫn cận tay (`EVIDENCE.md` ghi "năm ngón" ở cảnh cận là sai với các khung này). Chọn ba ngón và ngón cái: ít nét hơn, ngón mập hơn, nhỏ vẫn đọc được.
- **R2 Nhịp mở tay của mẫu**: ngón cái rời trước khoảng 3 khung, rồi út, giữa, trỏ nối nhau, xong sau khoảng 9–10 khung. Khớp số đo 6–10 khung của một cử chỉ.
- **R3 Vì sao tay cũ giật**: `between()` trộn mọi điểm theo một `k`, còn `view` và `over` đổi hẳn ở 0,5; cả động tác chỉ 4 khung (`scene.ts`, `(i - at + 1) / 4`).
- **R4 Khuỷu cao su**: `arm()` vẽ một đường cong qua khuỷu bằng một nét. Mẫu vẽ hai ống, ống cẳng tay có viền kín đè lên ống trên.
- **R5 Khoá cảnh**: `kit_key` chỉ quyết định có giải lại hay không; `key` là mã dữ liệu mọi khung. Nhưng `stage_sheets` và `bundle_key` tính mọi tệp của `kit/stage/`, nên không sửa thư mục đó.
- **R6 Chọn kiểu bằng `import`** thay vì cờ trong `film.json`: `own` đã gồm `cast.ts` nên đổi kiểu tự làm cảnh cũ hết hạn, và bảng Design cũng đọc đúng bộ vẽ mà không cần thêm cờ.
