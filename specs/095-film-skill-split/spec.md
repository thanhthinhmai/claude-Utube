# Feature Specification: Gọn hướng dẫn làm phim

**Feature Branch**: `095-film-skill-split` · **Created**: 2027-01-01 · **Mức**: Nhẹ
**Input**: "ok làm như đề xuất" (đề xuất: tách skill `film-make` 77 KB theo loại phim, như vừa làm với tệp gốc ở specs/094)

## US1 - Mỗi phim chỉ đọc phần của mình (P1)
1. **Given** một phim bất kỳ, **When** agent mở hướng dẫn làm phim, **Then** chỉ nạp luồng chung và bảng chỉ chỗ; phần theo loại phim được đọc khi phim thuộc loại đó.
2. **Given** việc làm phim trên app, **When** agent của app được bảo đọc một mục, **Then** lời dặn trỏ đúng tệp chứa mục đó.

## Requirements
- **FR-001**: Nội dung chuyển nguyên văn, tên mục giữ nguyên; không thêm, bớt hay đổi luật nào.
- **FR-002**: Bảng chỉ chỗ ghi rõ khi nào **phải** đọc tệp nào, trước khi bắt đầu phim.

## Success Criteria
- **SC-001**: Tệp hướng dẫn chính ≤ 32.000 byte (trước 77.493).
- **SC-002**: (một lần) 0 dòng bị mất.
- **SC-003**: Mọi tệp được trỏ tới đều tồn tại; mọi mục mà lời dặn của app nhắc đều nằm đúng tệp.
- **SC-004**: Agent thật, được giao 4 loại phim khác nhau, chọn đúng tệp cần đọc 4/4.
