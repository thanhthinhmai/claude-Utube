# Feature Specification: qc shots tăng dần giữ số đo gốc theo từng chế độ vẽ

**Feature Branch**: `051-qc-mode-baselines`

**Created**: 2026-12-03

**Status**: Draft

**Input**: User description: "qc shots tăng dần của phim Remotion (specs/050 US4) không mất số đo gốc khi chạy qc lúc video thô chưa khớp code (đã sửa shot nhưng chưa fix). Hiện tại khoá gốc chứa chế độ vẽ dự kiến (video/still) nên một lượt qc ở chế độ still ghi đè số đo gốc của chế độ video, và lượt qc sau fix phải đo cả phim. Muốn: giữ số đo gốc riêng cho từng chế độ vẽ, để lượt qc sau fix chỉ đo shot đổi và shot kề bên, dù trước đó có lượt qc ở chế độ khác. Mức Nhẹ."

Mức quy trình: **Nhẹ**. Spec chỉ có user story P1, các yêu cầu chính và tiêu chí thành công đo được.

## Bối cảnh

Spec 050 (US4) làm cho `qc shots` của phim Remotion chỉ đo lại shot đổi và shot kề bên. Khung qc có hai cách lấy:

- **video**: cắt từ video thô, khi video thô khớp với code hiện tại.
- **still**: Remotion vẽ từng khung, khi video thô không khớp code, tức là đã sửa shot nhưng chưa `fix`.

Bản đo thật trên `whatif-ngu-ho` (2026-12-03) cho thấy một giới hạn:

1. Người làm phim sửa S20.
2. Họ chạy `qc shots` trước khi `fix`. qc chạy ở chế độ still, đo lại cả phim (~5 phút) và thay số đo gốc của chế độ video.
3. Sau `fix`, `qc shots` chạy lại ở chế độ video. Số đo gốc lúc này là bản still, không khớp, nên qc lại đo cả phim (~5 phút) thay vì ~21 giây.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Lượt qc ở chế độ khác không làm mất số đo gốc (Priority: P1)

Người làm phim (hoặc Claude trong việc của app) sửa vài shot. Họ chạy `qc shots` một lần trước khi `fix` để xem nhanh, rồi `fix`, rồi chạy `qc shots` lần nữa. Lượt sau `fix` chỉ đo các shot đã đổi và shot kề bên, như khi không có lượt qc chen giữa.

**Why this priority**: Đây là toàn bộ giá trị của tính năng. Một lượt qc chen giữa hiện làm mất ~5 phút ở lượt sau.

**Independent Test**: Trên phim giả, chạy chuỗi qc (video) → sửa shot → qc (still) → fix → qc (video). Lượt cuối chỉ vẽ và đo shot đổi cùng shot kề bên, và cho cùng danh sách lỗi như `qc shots --full`.

**Acceptance Scenarios**:

1. **Given** đã có số đo gốc ở chế độ video và người dùng sửa S5, **When** chạy `qc shots` khi chưa `fix` (chế độ still), rồi `fix`, rồi `qc shots`, **Then** lượt cuối chỉ đo S4, S5, S6, và danh sách lỗi bằng `qc shots --full`.
2. **Given** đã có số đo gốc ở cả hai chế độ, **When** người dùng chạy `qc shots` ở chế độ still lần thứ hai sau khi sửa thêm một shot, **Then** lượt đó chỉ đo shot đổi so với lần still trước cùng shot kề bên.
3. **Given** chưa có số đo gốc cho chế độ đang dùng, **When** chạy `qc shots`, **Then** qc đo cả phim và lưu số đo gốc cho chế độ đó, không xoá số đo gốc của chế độ kia.
4. **Given** `--full`, **When** chạy `qc shots --full`, **Then** qc đo cả phim và chỉ thay số đo gốc của chế độ đang dùng.

### Edge Cases

- Phần chung (kit, code chung, giọng, kế hoạch, phong cách) đổi: số đo gốc của chế độ đang dùng không còn khớp, nên qc đo cả phim, như 050.
- Ở chế độ video, `frames_gen` của video thô tăng (một lượt fix đã mã hoá lại khung): số đo gốc video không khớp, nên qc đo cả phim, như 050.
- Lần trước ở cùng chế độ still nhưng vẽ bằng GPU, lần này bằng software (hoặc ngược lại): qc đo cả phim, như 050.
- Ảnh khung trong `.check/shots/` dùng chung cho hai chế độ, và khung cắt từ video khác khung Remotion vẽ từng byte (đo thật 2026-12-03). Một lượt ở chế độ này vẽ đè ảnh của chế độ kia. Mỗi chế độ giữ bản sao ảnh của mình; khi dùng lại khung, ảnh đúng được đặt lại. Không có bản sao đúng thì shot đó được đo lại (FR-007).
- Phim có tệp số đo gốc kiểu cũ của 050 (một tệp chung): tệp đó vẫn dùng được cho chế độ đã ghi trong nó; không có lỗi nào.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: qc shots của phim Remotion PHẢI giữ số đo gốc riêng cho từng chế độ lấy khung (video và still).
- **FR-002**: Mỗi lượt qc PHẢI so với số đo gốc của chính chế độ nó sẽ dùng, và chỉ ghi lại số đo gốc của chế độ đó.
- **FR-003**: Một lượt qc ở chế độ này KHÔNG ĐƯỢC xoá hoặc làm sai số đo gốc của chế độ kia.
- **FR-004**: Mọi điều kiện đo cả phim của 050 vẫn giữ nguyên trong từng chế độ: phần chung đổi, `frames_gen` đổi (video), cách vẽ GPU/software đổi (still), `--full`, khung lần trước chưa đo.
- **FR-005**: Kết quả qc tăng dần PHẢI cho cùng danh sách lỗi như `qc shots --full` trên cùng phim.
- **FR-006**: Số đo gốc kiểu cũ (một tệp chung của 050) PHẢI được đọc như số đo gốc của chế độ ghi trong nó.
- **FR-007**: Một khung chỉ được dùng lại khi ảnh của nó trên đĩa đúng là ảnh đã đo lúc lưu số đo gốc. Ảnh thiếu hoặc khác thì shot đó vào tập đo lại, cùng hai shot kề bên. Ảnh bị chế độ kia vẽ đè mà còn bản sao đúng của chế độ này thì đặt lại, không đo lại.
- **FR-008**: Nhãn cỡ và góc của một shot không đổi PHẢI được dùng lại qua cả hai chế độ, kể cả trong lượt đo cả phim vì chế độ đó chưa có số đo gốc.

### Key Entities

- **Số đo gốc theo chế độ**: số đo từng khung qc, mã từng shot và khoá chung của một lượt qc, lưu riêng cho chế độ video và chế độ still.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Chuỗi qc (video) → sửa 1 shot → qc (still) → fix → qc (video) trên phim giả: lượt cuối chỉ vẽ 3 shot (shot đổi và hai shot kề), và danh sách lỗi giống hệt `--full`.
- **SC-002**: Trên phim như `whatif-ngu-ho` (240 shot), lượt `qc shots` sau `fix` một shot vẫn ≤ 1,5 phút, dù trước đó có một lượt qc ở chế độ still.
- **SC-003**: Mọi test của 050 (`test_qc_incremental`) vẫn đạt.

## Assumptions

- Chỉ áp dụng cho phim Remotion. Phim trang web và After Effects không có qc tăng dần.
- Ảnh khung trong `.check/shots/` vẫn dùng chung cho hai chế độ (bảng ảnh và app đọc ở đó); mỗi chế độ giữ thêm bản sao riêng để đặt lại.
- Nhãn cỡ và góc (`labels.json`) là nội dung hình của shot, không phụ thuộc chế độ. Đo thật cho thấy khoá của nhãn ở 050 có chứa chế độ, nên lượt sau một lượt still gán nhãn lại cả phim (~3 phút gọi Opus). Vì vậy nhãn dùng khoá không có chế độ (FR-008).
- SC-002 được kiểm bằng một lượt đo thật trên `whatif-ngu-ho` sau khi làm xong; không tốn credit ngoài một lượt gán nhãn vài shot bằng Opus.
