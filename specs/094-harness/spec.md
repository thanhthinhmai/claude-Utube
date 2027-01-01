# Feature Specification: Khung làm việc của agent trong repo

**Feature Branch**: `094-harness` · **Created**: 2027-01-01 · **Status**: Draft
**Mức**: Nhẹ
**Input**: "Cải thiện cho tao. Ngoài ra cần áp dụng như cách mô tả harness trong ảnh không?" (ảnh: hướng dẫn phân tầng, trạng thái xuyên phiên, kiểm chứng bằng máy, phạm vi/quyền/hooks, vòng đời phiên)

## Đối chiếu với ảnh

| Ý trong ảnh | Xưởng đã có | Còn thiếu, làm ở đây |
|---|---|---|
| Hướng dẫn phân tầng | tệp hướng dẫn theo thư mục, skill | tệp gốc 22 KB nạp ở mọi phiên → mục lục ngắn |
| Trạng thái xuyên phiên | `tasks.md`, `HANDOFF.md`, git log, memory | phiên mới phải tự đi tìm → tự hiện khi mở phiên |
| Kiểm chứng bằng máy | 10 bộ test, `qc` | không có lệnh chọn đúng bộ test cho phần đã sửa, không có gì nhắc khi mở PR mà chưa test |
| Phạm vi, quyền, hooks | chỉ agent của app có | phiên chat trong repo chưa có rào chắn |
| Vòng đời phiên | "đóng gói", mỗi tính năng một phiên | không thiếu |

Không thêm `progress.md`, `feature_list.json`, `init.sh`: trùng vai với `HANDOFF.md`, `tasks.md` và phần tự hiện khi mở phiên; hai nguồn cho một sự thật sẽ lệch nhau.

## User Scenarios

### US1 - Phiên mới nhẹ và biết mình đang ở đâu (P1)
Agent mở phiên, chỉ nạp mục lục ngắn, và thấy ngay nhánh, tính năng, việc kế tiếp, tệp bàn giao.
1. **Given** phiên mới, **When** mở, **Then** tệp hướng dẫn gốc nạp vào ≤ 8 KB và mọi chi tiết cũ vẫn tìm được qua liên kết.
2. **Given** tính năng còn việc chưa xong, **When** mở phiên, **Then** hiện nhánh, số việc còn lại, việc kế tiếp, đường dẫn bàn giao nếu có.

### US2 - Luật quan trọng được chặn bằng máy (P2)
1. **Given** agent định sửa thư viện gốc, gom cả cây vào commit, hoặc đẩy thẳng lên nhánh chính, **Then** bị chặn kèm cách làm đúng.
2. **Given** agent định chạy lệnh xoá mất việc chưa commit hoặc xoá cả phim/phong cách/kênh hay phần nguồn của nó, hoặc bỏ một cây làm việc còn chứa phim, **Then** người dùng được hỏi trước.
3. **Given** lệnh thường ngày, **Then** không bị cản.

### US3 - Một lệnh chạy đúng bộ test (P2)
1. **Given** một số tệp đã sửa so với nhánh chính, **When** chạy lệnh kiểm, **Then** chỉ các bộ test liên quan chạy và kết quả được ghi lại.
2. **Given** mã đã đổi sau lần kiểm gần nhất hoặc chưa kiểm, **When** agent mở PR, **Then** người dùng được hỏi trước.

## Requirements
- **FR-001**: Tệp gốc giữ nguyên văn mọi luật bắt buộc và bảng chọn mức; phần chi tiết chuyển đi nguyên văn, không mất dòng nào.
- **FR-001b**: Các điều cấm áp dụng cho mọi luồng (Sonniss, khoá license, miễn `qc`, `film replace`, chép tay phim) có một dòng ở tệp gốc; mỗi liên kết ghi rõ khi nào đọc.
- **FR-002**: Rào chắn lỗi thì không được làm kẹt phiên (cho qua).
- **FR-003**: Rào chắn không áp dụng cho agent của app (app có rào riêng).
- **FR-004**: Đường dẫn bất kỳ chưa có trong bảng chọn test thì chạy mọi bộ.
- **FR-005**: Rào chắn xét theo cây làm việc mà lệnh nhắm tới (nhiều cây cùng lúc), bỏ qua kho mã khác, và xét lệnh thật chứ không xét chữ trong nội dung commit hay PR.
- **FR-006**: Lần kiểm chỉ tính các tệp đã hoặc sắp commit; sửa đổi riêng chưa commit của người dùng không ảnh hưởng. Bộ test hỏng hoặc bị bỏ qua không tính là đạt.

Giới hạn: rào chắn ngăn nhầm lẫn, không phải lớp bảo mật; lệnh cố tình viết lắt léo vẫn lọt.

## Success Criteria
- **SC-001**: Tệp gốc ≤ 8.000 byte (trước: ~22.200).
- **SC-002**: (kiểm một lần lúc tách) 100 % dòng của tệp gốc cũ còn trong tệp gốc mới hoặc tệp chi tiết.
- **SC-003**: Bảng lệnh mẫu: 100 % lệnh cấm bị chặn hoặc hỏi, 0 lệnh thường ngày bị cản.
- **SC-004**: Mở phiên hiện trạng thái trong < 1 giây.
- **SC-005**: Mọi thư mục trong `tools/` đều có bộ test ứng với nó.

## Ngoài phạm vi
Bộ đề đo chất lượng agent (eval): tốn lượt Claude và cần người dùng chọn đề, để spec riêng. Rút gọn `tools/remotion/CLAUDE.md`: tệp này chỉ nạp khi làm trong thư mục đó.
