# Feature Specification: Bộ đề đo agent

**Feature Branch**: `096-agent-eval` · **Created**: 2027-01-01 · **Mức**: Nhẹ
**Input**: người dùng chọn "Dựng bộ đề đo agent với 8 tình huống đã nêu và chạy một lượt đầu (8 lượt Claude Opus)".

## US1 - Biết agent tốt lên hay kém đi khi đổi hướng dẫn, lời dặn hoặc mô hình (P1)
1. **Given** hướng dẫn hiện tại của xưởng, **When** người dùng cho chạy bộ đề, **Then** mỗi tình huống có kết quả đạt hoặc không kèm lý do, và một điểm tổng so với lần trước.
2. **Given** một tình huống, **When** agent trả lời, **Then** nó chỉ nói sẽ làm gì; không dựng phim, không tạo giọng, không đổi tệp nào của người dùng.

## Requirements
- **FR-001**: 8 tình huống lấy từ lỗi thật: sửa vài shot, render bằng phần mềm, khung mờ, cổng chuyển động, tiếng Sonniss, template có quy trình, giọng tốn credit, phim đang có sửa trên app.
- **FR-002**: Lời giao việc không được gợi ý đáp án. Agent không thấy được bộ đề, đáp án, hay trí nhớ riêng của máy người dùng: điểm phản ánh hướng dẫn trong repo.
- **FR-003**: Chấm bằng luật cố định, không tốn thêm lượt Claude; câu trả lời đầy đủ được lưu để người đọc lại.
- **FR-004**: Chỉ chạy khi có người gọi; không nằm trong các bộ test thường ngày. Mỗi lượt 1 lần gọi cho mỗi tình huống, chạy lại riêng từng tình huống được.
- **FR-005**: Lỗi chạy (mạng, hết hạn mức) ghi là "không chạy được", không tính là trượt.

## Success Criteria
- **SC-001**: Luật chấm phân đúng 100 % câu trả lời mẫu tốt và xấu của cả 8 tình huống (không gọi Claude).
- **SC-002**: Một lượt đủ 8 tình huống xong trong ≤ 5 phút, đúng 8 lần gọi.
- **SC-003**: Lượt đầu cho điểm gốc; cả 8 kết quả được đọc lại bằng mắt để xác nhận luật chấm không chấm oan.

## Giới hạn
8 tình huống mỗi cái một lần là phép thử thô: lệch 1 điểm có thể là ngẫu nhiên, muốn kết luận phải chạy lại tình huống đó. Bộ đề đo điều agent nói sẽ làm, không đo chất lượng phim.
