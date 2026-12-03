# Feature Specification: lưu một phim Remotion thành template để làm phim sau

**Feature Branch**: `052-remotion-templates`

**Created**: 2026-12-03

**Status**: Draft

**Input**: User description: "lưu cho tao template để tao có thể tái sử dụng" (dạng phim của `whatif-ngu-ho`: What If Remotion, tập dài nhiều chương).

Mức quy trình: **Nhẹ**. Spec chỉ có user story P1, các yêu cầu chính và tiêu chí thành công đo được.

## Bối cảnh

`sh bin/studio remotion new <phim> --whatif` đã cho luồng 8 bước và tri thức chung của thể loại (`tools/remotion/refs/`, `tools/remotion/kit/`). Nhưng phần riêng mà một phim đã làm ra thì không dùng lại được, vì `films/` không vào git:

- `episode/parts.tsx`: bối cảnh, đạo cụ, hiệu ứng, trang phục tự vẽ (ngủ hộ: `SisRoom`, `Hall`, `NightTown`, `Teddy`, `Contract`, `BigClock`, `BreadCart`, `LeafHat`, `SilverThread`, `SleepGlow`, `SELLER`…);
- `episode/index.tsx`: look của phim (màu, khung, chip);
- các thiết lập trong `episode/episode.json`: giọng (`voice`), khoảng lặng (`gaps`), nhạc theo tâm trạng (`sound`), khung chương (`chapters`: nhịp, tên, tâm trạng).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Lưu phim đã làm thành template rồi mở phim mới từ nó (Priority: P1)

Người dùng làm xong một phim ưng ý (như ngủ hộ). Họ lưu nó thành một template có tên. Lần sau, họ (hoặc Claude) mở phim mới từ template đó: phim mới có sẵn mọi phần vẽ riêng, look, giọng, nhạc và khung chương của phim cũ, nhưng chưa có kịch bản, shot hay âm thanh, để đi lại luồng 8 bước với đề mới.

**Why this priority**: Đây là toàn bộ giá trị của tính năng.

**Independent Test**: Lưu `whatif-ngu-ho` thành template, mở một phim mới từ template, rồi dựng thử phim mới: dựng được, và phim mới dùng được mọi phần vẽ riêng của ngủ hộ.

**Acceptance Scenarios**:

1. **Given** phim Remotion `whatif-ngu-ho`, **When** lưu thành template `whatif-ngu-ho`, **Then** template nằm trong phần phong cách riêng của xưởng (vào git, hiện ở trang phong cách của app như mọi phong cách riêng), gồm phần vẽ riêng, look, thiết lập giọng, khoảng lặng, nhạc theo tâm trạng, khung chương (không có giờ bắt đầu và kết thúc), và một trang mô tả liệt kê từng phần vẽ riêng.
2. **Given** template đã lưu, **When** mở phim mới `<phim>` từ template, **Then** phim mới có `method` như phim gốc, có phần vẽ riêng và look của phim gốc, có thiết lập giọng, nhạc, khung chương, và có bộ shot khởi đầu dựng được.
3. **Given** phim mới vừa mở từ template, **When** dựng thử, **Then** dựng không lỗi.
4. **Given** phim gốc có master, **When** lưu template, **Then** template có một ảnh xem trước: mỗi phần vẽ riêng một khung cắt từ master ở shot đầu tiên có dùng phần đó, ghi tên phần.
5. **Given** đã có vài template, **When** người dùng xem danh sách template, **Then** thấy tên, phim gốc, ngày lưu và số phần vẽ riêng.

### Edge Cases

- Tên template đã có: lưu từ chối, trừ khi người dùng nói rõ ghi đè. Tên trùng một phong cách học được (không phải template): luôn từ chối, kể cả khi nói ghi đè.
- Phim gốc không phải Remotion, hoặc thiếu `episode/`: lưu từ chối, có lý do.
- Phim gốc không có `parts.tsx` (mọi thứ dùng kit): template vẫn lưu được, trang mô tả ghi không có phần vẽ riêng.
- Phim gốc chưa có master (ví dụ một bộ dàn nhân vật và bối cảnh, chưa phải phim): ảnh xem trước lấy từ ảnh tĩnh của lần dựng thử; không có cả hai thì template lưu được, không có ảnh xem trước, có ghi chú.
- Phần vẽ riêng dùng tệp trong `public/` của phim gốc (ngoài giọng, nhạc, tiếng): lưu cảnh báo tên tệp và không chép, vì template không mang tệp phương tiện.
- Mở phim mới từ template không có: từ chối, in danh sách template có.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Xưởng PHẢI lưu được một phim Remotion thành template có tên, trong phần phong cách riêng của xưởng (vào git), để template hiện cùng các phong cách riêng: có dòng mô tả, trang mô tả và ảnh đại diện (ghép từ ảnh xem trước).
- **FR-002**: Template PHẢI giữ: `film.json` (bộ máy, fps, `method`), phần vẽ riêng, look của phim, thiết lập giọng, khoảng lặng, nhạc theo tâm trạng và khung chương (mã, nhịp, tên, tâm trạng).
- **FR-003**: Template KHÔNG ĐƯỢC chứa: kịch bản, nguồn khoa học, danh sách shot, mã shot, mốc lời đọc (`words.json`), giờ chương, kết quả tự soi, tệp âm thanh hay hình (`public/`, `out/`, master).
- **FR-004**: Template PHẢI có trang mô tả tự sinh: phim gốc, ngày lưu, danh sách phần vẽ riêng (tên, loại nếu đoán được), giọng, các tâm trạng nhạc, số chương; và ảnh xem trước khi phim gốc có master (acceptance 4).
- **FR-005**: Xưởng PHẢI mở được phim mới từ một template; phim mới dựng được ngay bằng bộ shot khởi đầu (acceptance 3).
- **FR-006**: Xưởng PHẢI liệt kê được các template đã lưu (acceptance 5), tách khỏi các phong cách học được.
- **FR-010**: Lưu template KHÔNG ĐƯỢC ghi đè hay sửa một phong cách học được.
- **FR-007**: Lưu template KHÔNG ĐƯỢC sửa phim gốc; mở phim từ template KHÔNG ĐƯỢC sửa template.
- **FR-008**: Bộ dựng chung (`tools/remotion/kit/`) KHÔNG đổi, để cache dựng của các phim cũ (specs/050) còn nguyên.
- **FR-009**: Skill `film-make` PHẢI chỉ cách dùng template khi làm phim What If (lưu sau khi giao phim, mở phim mới từ template).

### Key Entities

- **Template phim Remotion**: một thư mục có tên, gồm khung phim (film.json, look, phần vẽ riêng, thiết lập), trang mô tả và ảnh xem trước tuỳ chọn; ghi phim gốc và ngày lưu.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Lưu `whatif-ngu-ho` thành template xong trong ≤ 1 phút; trang mô tả liệt kê đủ mọi phần vẽ riêng xuất ra của `parts.tsx` (đếm khớp 100%).
- **SC-002**: Phim mới mở từ template dựng không lỗi ngay lần đầu, và dùng được ít nhất một phần vẽ riêng của phim gốc trong một shot thử.
- **SC-003**: Template không chứa tệp âm thanh, video, kịch bản hay mã shot của phim gốc (kiểm bằng test).
- **SC-004**: Mọi test hiện có của Remotion và filmcheck vẫn đạt.

## Assumptions

- Chỉ áp dụng cho phim Remotion (cả What If và không What If). Phim trang web và After Effects đã có hệ phong cách riêng (`my-styles/`, kho Cast).
- Đưa phần vẽ riêng vào bộ dựng chung là việc khác, làm sau nếu cần; template giữ chúng nguyên trong phần vẽ riêng của nó.
- Người dùng chọn (2026-12-03): template lưu trong `my-styles/<tên>/`, cạnh các phong cách học được. Template không theo khung 11 mục của phong cách học được (nguyên tắc VIII chỉ áp cho phong cách học từ video); nó ghi rõ nguồn là một phim của xưởng. App desktop đọc `my-styles/` của chủ xưởng như mọi phong cách riêng (`app import` chép sang).
- Ảnh xem trước cắt từ master có sẵn, không dựng lại gì, không tốn credit.
