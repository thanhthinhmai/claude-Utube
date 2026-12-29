# Feature Specification: Vẽ nhanh hơn cho phim người phẳng trong bối cảnh 3D (đợt 1)

**Feature Branch**: `089-stage-faster`

**Created**: 2026-12-29

**Status**: Draft, chờ người dùng duyệt

**Mức**: Đầy đủ

**Input**: Chủ xưởng hỏi vì sao một phim 29 phút phải vẽ rất lâu, và quy trình đã tối ưu chưa. Sau video thử 95 giây ngày 2026-12-29, chủ xưởng đồng ý thử đợt 1: vẫn vẽ trọn cảnh ở từng khung, 16 mẫu, 25 khung/giây, bớt các chỗ chờ, và duyệt một đoạn ngắn trước khi vẽ cả phim.

## Số đo làm căn cứ (2026-12-29, RTX 5060, 1920×1080)

| Việc | Số đo | Nguồn |
|---|---|---|
| 32 mẫu | 0,75–0,86 giây/khung với một Blender | vài cảnh "Bánh cô Ba" |
| 16 mẫu, hai Blender, không vẽ người cùng lúc | khoảng 0,39 giây/khung | S5 và S22, 103 khung |
| 16 mẫu, hai Blender, **vẽ người cùng lúc** | khoảng 0,47 giây/khung (chậm đi khoảng 21 %) | cùng hai cảnh |
| Vẽ lớp người | trung bình khoảng 0,22 giây/khung; cảnh nhiều người 0,39, và 0,48 khi vẽ cùng lúc với Blender | cả phim; S10 và S41, 169 khung |
| Nạp một bối cảnh | 10–29 giây | nhiều cảnh |

Suy ra cho phim 29 phút, 43.500 khung (**ước tính, chưa đo trên phim dài**): hiện tại khoảng 11 giờ; 16 mẫu, làm nối tiếp khoảng 7,4 giờ; 16 mẫu, vẽ người cùng lúc khoảng 5,5–6 giờ. Cảnh nhiều người có thể bị lớp người giữ nhịp, nên chậm hơn mức này.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Vẽ xong nhanh hơn mà hình không kém (Priority: P1)

Chủ xưởng cho vẽ phim. Máy vẽ lớp người của nhóm cảnh sau trong lúc Blender vẽ nhóm cảnh trước, và dùng 16 mẫu. Hình nhìn như trước.

**Why this priority**: Đây là phần giảm giờ nhiều nhất, có ích cho mọi phim loại này.

**Independent Test**: Vẽ lại "Bánh cô Ba" từ đầu trên bản sao, so thời gian và hình với bản đang có.

**Acceptance Scenarios**:

1. **Given** một phim chưa vẽ cảnh nào, **When** vẽ đủ khung, **Then** lớp người và Blender chạy gối nhau, và lệnh in thời gian từng phần.
2. **Given** nhiều cảnh cùng nơi và cùng giờ trong một lượt vẽ, **When** Blender vẽ, **Then** mỗi Blender chỉ nạp bối cảnh đó một lần, kể cả khi các cảnh không liền nhau trong phim.
3. **Given** một phim cũ đã vẽ 32 mẫu, **When** xưởng lên bản mới, **Then** ảnh cũ vẫn dùng được, bước đã duyệt không bị cũ, và sửa một cảnh thì cảnh đó vẽ cùng số mẫu với phần còn lại.
4. **Given** máy thiếu bộ nhớ, **When** không đủ chỗ để chạy gối nhau, **Then** lệnh báo một dòng, làm nối tiếp và vẫn vẽ xong.
5. **Given** lượt vẽ bị ngắt giữa chừng, **When** chạy lại, **Then** chỉ vẽ các khung còn thiếu.

### User Story 2 - Duyệt một đoạn ngắn trước khi vẽ cả phim (Priority: P1)

Chủ xưởng xem đoạn 60–90 giây đầu đã vẽ đủ chất lượng, có tiếng. Chỉ khi đoạn này được duyệt, máy mới vẽ đủ khung các đoạn sau.

**Why this priority**: Sai kiểu hình mà phát hiện muộn thì mất nhiều giờ vẽ lại.

**Independent Test**: Phim có từ hai phần trở lên: xin vẽ phần hai khi phần đầu chưa duyệt, rồi duyệt và xin lại.

**Acceptance Scenarios**:

1. **Given** phần đầu chưa được duyệt video, **When** có lệnh vẽ đủ khung một phần khác, **Then** lệnh từ chối và nói đang chờ duyệt phần nào.
2. **Given** phần đầu đã được duyệt, **When** vẽ phần khác, **Then** chạy bình thường.
3. **Given** phần đầu đã vẽ, **When** gửi duyệt, **Then** trang việc ghi thời gian vẽ thật của phần này và ước tính cho phần còn lại.
4. **Given** phim ngắn hơn 90 giây, **When** vẽ, **Then** không có bước chờ này.

### User Story 3 - Lỗi bối cảnh lộ ra trước khi vẽ (Priority: P2)

Bối cảnh vừa viết xong được vẽ vài ảnh nhỏ và tự soi, trước khi vẽ cảnh nào.

**Why this priority**: Các lỗi này trước đây chỉ thấy sau khi đã vẽ nhiều cảnh.

**Independent Test**: Chạy trên bộ bối cảnh có lỗi cố ý và trên các bối cảnh đã duyệt của "Bánh cô Ba".

**Acceptance Scenarios**:

1. **Given** bối cảnh trong nhà để lộ trời phía trên tường, quá tối hoặc cháy sáng ở góc máy cảnh dùng, **When** soi, **Then** báo đúng lỗi, góc máy và cách sửa, và chưa cho vẽ cảnh dùng bối cảnh đó.
2. **Given** tường trống lớn, **When** soi, **Then** chỉ nhắc, không chặn.
3. **Given** bối cảnh ban đêm, **When** soi, **Then** dùng ngưỡng của ban đêm.
4. **Given** bối cảnh không đổi, **When** chạy lại, **Then** dùng kết quả cũ, không vẽ lại ảnh soi.

### User Story 4 - Duyệt nhân vật và bối cảnh sớm (Priority: P2)

Chủ xưởng duyệt bảng nhân vật, bối cảnh, đạo cụ ngay khi chúng xong, không chờ vẽ các cảnh của phim.

**Why this priority**: Hiện bảng Design bị từ chối khi còn cảnh chưa vẽ, dù bảng đó không dùng tới cảnh.

**Independent Test**: Phim chưa vẽ cảnh nào: dựng và gửi duyệt Design.

**Acceptance Scenarios**:

1. **Given** chưa cảnh nào được vẽ, **When** dựng bảng Design, **Then** bảng dựng được và gửi duyệt được.
2. **Given** một bảng dùng hình của một cảnh chưa vẽ, **When** dựng, **Then** chỉ bảng đó bị từ chối, kèm tên cảnh.
3. **Given** cảnh chưa vẽ, **When** dựng video, **Then** vẫn bị từ chối như trước.

### User Story 5 - Phim dài không bị ngắt ở phút 60 (Priority: P2)

Một lượt chạy trên app được đủ thời gian cho độ dài phim, và thời gian máy vẽ đang tiến triển không làm việc bị báo lỗi.

**Why this priority**: Ngày 2026-12-29, một việc 28 phút phim hỏng vì một lượt chạy tối đa 60 phút.

**Independent Test**: Chạy việc giả có đồng hồ giả, một phim ngắn và một phim 29 phút.

**Acceptance Scenarios**:

1. **Given** phim 29 phút, **When** một lượt chạy quá 60 phút mà vẫn tiến triển, **Then** việc chạy tiếp.
2. **Given** Claude không trả lời và máy không vẽ gì trong 30 phút, **When** tới hạn, **Then** việc vẫn bị dừng như trước.
3. **Given** lượt chạy chạm giới hạn mới, **When** bị dừng, **Then** trang việc nói rõ giới hạn và phần đã vẽ được giữ.

### Edge Cases

- Lớp người vẽ chậm hơn Blender: Blender chờ, không vẽ khung thiếu người.
- Lớp người hoặc Blender lỗi khi đang gối nhau: dừng cả hai, giữ khung đã xong, báo đúng bên lỗi.
- Việc khác đang giữ GPU: chờ theo thứ tự như hiện nay; gối nhau chỉ trong cùng một phim.
- Máy rơi về vẽ bằng phần mềm: dừng và hỏi, không vẽ tiếp.
- Đổi thứ tự phần hoặc sửa phần đầu sau khi duyệt: phần đầu cần duyệt lại trước khi vẽ thêm phần mới; phần đã vẽ được giữ.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Phim mới loại này PHẢI vẽ đủ khung với 16 mẫu và mặc định 25 khung/giây, không bỏ hay lặp khung để giảm việc.
- **FR-002**: Phim đã có ảnh 32 mẫu PHẢI giữ 32 mẫu, tới khi chủ xưởng đổi. Lên bản mới KHÔNG ĐƯỢC làm cũ ảnh hay bước đã duyệt.
- **FR-003**: Xưởng PHẢI vẽ lớp người gối với Blender khi máy đủ bộ nhớ, và chuyển sang làm nối tiếp khi không đủ.
- **FR-004**: Trong một lượt vẽ, mỗi Blender PHẢI nạp mỗi bối cảnh (nơi và giờ) nhiều nhất một lần, trừ khi phải khởi động lại.
- **FR-005**: Kết quả của cách gối nhau PHẢI giống cách nối tiếp với cùng số mẫu.
- **FR-006**: Mỗi lượt vẽ PHẢI in và lưu số khung, thời gian lớp người, thời gian Blender, thời gian nạp bối cảnh và tổng thời gian.
- **FR-007**: Phim từ hai phần trở lên PHẢI chờ phần đầu (60–90 giây) được duyệt video trước khi vẽ đủ khung phần khác. Bản nháp không bị chặn.
- **FR-008**: Yêu cầu duyệt phần đầu PHẢI kèm thời gian vẽ thật và ước tính phần còn lại.
- **FR-009**: Mỗi bối cảnh PHẢI được soi ở các góc máy đại diện mà cảnh dùng, trước khi vẽ cảnh. Lộ trời, quá tối và cháy sáng thì chặn; tường trống thì nhắc.
- **FR-010**: Miễn một lỗi soi bối cảnh chỉ chủ xưởng làm được, theo từng bối cảnh, kèm lý do.
- **FR-011**: Design PHẢI dựng và gửi duyệt được khi chưa vẽ cảnh nào, trừ bảng dùng trực tiếp hình của cảnh đó.
- **FR-012**: Giới hạn một lượt chạy PHẢI tính theo độ dài phim, không dưới 60 phút, và có mức trần. Luật dừng sau 30 phút không có tiến triển PHẢI giữ nguyên.
- **FR-013**: Mọi việc trên PHẢI chạy được từ chat và trong việc của app, chỉ trên GPU.
- **FR-014**: Hướng dẫn người dùng và hướng dẫn làm phim PHẢI được cập nhật theo.

### Key Entities

- **Lượt vẽ**: phim, các cảnh, số mẫu, số khung, thời gian từng phần.
- **Kết quả soi bối cảnh**: bối cảnh, giờ, góc máy, các lỗi, miễn trừ và lý do.
- **Phần đầu**: phần video dùng làm mẫu, trạng thái duyệt, thời gian vẽ thật.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Vẽ lại đủ khung toàn bộ "Bánh cô Ba" từ đầu, kể cả lớp người và nạp bối cảnh, mất không quá 60 % thời gian của cách hiện tại, đo cùng máy.
- **SC-002**: Trung bình không quá 0,55 giây/khung trên phim đó (tương đương khoảng 6,6 giờ cho phim 29 phút).
- **SC-003**: Chủ xưởng xem cạnh nhau bản cũ và bản mới của phim đó và chấp nhận hình.
- **SC-004**: Bộ soi bắt được mọi bối cảnh lỗi cố ý và không chặn bối cảnh nào của "Bánh cô Ba".
- **SC-005**: Soi một bối cảnh mất không quá 1 phút.
- **SC-006**: Phim 29 phút không bị dừng vì giới hạn thời gian khi vẫn tiến triển.
- **SC-007**: Sau khi lên bản mới, không ảnh hay bước đã duyệt nào của phim cũ bị đòi làm lại.

## Assumptions

- "Phần đầu" dùng cách chia phần đang có của phim.
- Giảm từ 32 xuống 16 mẫu làm hơi nước và bóng mềm nhiều hạt hơn một chút; chủ xưởng đã xem ảnh so sánh và đồng ý thử.
- Bản nháp giữ 8 mẫu và nửa cỡ.
- Giờ vẽ không gồm thời gian Claude viết cảnh, chờ duyệt và ghép video.

## Out of Scope (đợt 2, chỉ làm khi đo xong đợt 1 mà vẫn chậm)

- Vẽ nền một lần rồi ghép người 2D lên. Video thử cho thấy chỉ 10/49 shot dùng được nền đơn giản, và còn lỗi ở vật chuyển động (rõ nhất ở giây 86).
- Thư viện bối cảnh dùng chung giữa các phim.
- Vẽ trên nhiều máy, thuê GPU, hoặc giảm số dáng mỗi giây.
