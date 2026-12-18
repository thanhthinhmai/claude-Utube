# Feature Specification: Dáng người lớn và kiểu áo cho nhân vật phim Remotion

**Feature Branch**: `074-adult-build`

**Created**: 2026-12-17

**Status**: Draft (mức Nhẹ)

**Input**: User description: "Dáng người lớn và kiểu áo cho rig Remotion: người lớn (MOM, GRANDPA, REX của coin-flip) chỉ là rig trẻ con phóng to 1,3 lần nên đầu to bằng hoặc hơn đầu trẻ; mọi người đều mặc hoodie có dây; tóc bạc 'flat' trông như mũ. Cần dáng người lớn, kiểu áo (hoodie, sweater, cardigan, dress), tóc ông (hói đỉnh, tóc hai bên). Phim cũ vẽ y hệt, không phải vẽ lại. Thử bằng bảng mẫu coin-flip-sheet trên Board của app."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Người lớn nhìn ra người lớn (Priority: P1)

Chủ xưởng mở bảng mẫu nhân vật trên Board của app và thấy mẹ, ông, người đàn ông mặc vest có dáng người lớn: đầu không to hơn đầu trẻ, thân và chân dài hơn, vai rộng hơn, cao hơn rõ rệt so với trẻ 12 tuổi. Mỗi người mặc một kiểu áo riêng (mẹ áo len hoặc váy, ông áo cardigan, Rex áo vest), ông có tóc hói đỉnh và tóc bạc hai bên. Nhìn bảng xếp hàng, chủ xưởng gọi đúng ai là trẻ, ai là người lớn mà không cần đọc nhãn.

**Why this priority**: Đây là lỗi chủ xưởng thấy trên bảng mẫu. Lỗi này chặn việc làm phim theo từng đoạn ngắn, vì bảng mẫu được duyệt sẽ thành chuẩn cho cả phim.

**Independent Test**: Vẽ lại bảng mẫu coin-flip-sheet (S1 xếp hàng, S3 MOM, S6 GRANDPA, S7 REX) và mở trên Board của app.

**Acceptance Scenarios**:

1. **Given** một nhân vật đặt dáng người lớn, **When** vẽ cạnh trẻ 12 tuổi ở cùng tỉ lệ, **Then** đầu người lớn không lớn hơn đầu trẻ, và người lớn cao khoảng 1,25–1,4 lần trẻ.
2. **Given** một nhân vật đặt kiểu áo len, cardigan hoặc váy, **When** vẽ ở 4 góc (thẳng, ¾, nghiêng, sau lưng), **Then** áo không có dây mũ hay mũ trùm, và mỗi kiểu nhận ra được: áo len cổ tròn, cardigan mở có cúc, váy dài qua hông.
3. **Given** ông đặt kiểu tóc hói, **When** vẽ thẳng, nghiêng và sau lưng, **Then** đỉnh đầu trống, tóc bạc ở hai bên và sau gáy, không còn giống chiếc mũ.
4. **Given** người lớn ngồi ghế, ngồi sofa, cầm đồ, chỉ tay, **When** phim đặt đồ vào tay hoặc đặt hông lên mặt ghế như với trẻ, **Then** đồ vẫn nằm đúng trong tay và hông vẫn chạm mặt ngồi.

---

### User Story 2 - Phim cũ không đổi (Priority: P1)

Mọi phim Remotion đã làm không dùng tuỳ chọn mới. Chúng phải vẽ ra y hệt từng điểm ảnh như trước, và không bị coi là "đã đổi" (không phải vẽ lại cả phim, không phải tự soi lại).

**Why this priority**: Vẽ lại một phim dài mất hàng giờ GPU. Sửa bộ dựng chung không được làm hỏng hay làm cũ phim đã giao.

**Independent Test**: So dấu bộ dựng của các phim hiện có trước và sau thay đổi, và so ảnh của một nhân vật không dùng tuỳ chọn mới.

**Acceptance Scenarios**:

1. **Given** một phim không dùng dáng hay kiểu áo mới, **When** tính dấu bộ dựng, **Then** dấu trùng với trước thay đổi.
2. **Given** một nhân vật không có tuỳ chọn mới, **When** vẽ, **Then** ảnh trùng từng điểm ảnh với bản trước thay đổi.

### Edge Cases

- Dáng người lớn kèm kiểu tóc hoặc mũ đã có (bob, buns, mũ lưỡi trai): tóc và mũ vẫn khớp đầu.
- Người lớn quay lưng (`back`), nghiêng (`yaw`), ngồi, nhảy, nằm: tay chân nối đúng vào thân dài hơn.
- Váy khi ngồi hoặc bước: váy không cắt ngang chân một cách kỳ quặc, và chân vẫn thấy bên dưới váy.
- Kiểu áo "vest" có sẵn (`extra: 'suit'`) giữ nguyên.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Nhân vật PHẢI có tuỳ chọn dáng gồm trẻ (mặc định, như hiện nay), người lớn và người già. Người lớn và người già có đầu không lớn hơn đầu trẻ, thân dài hơn, chân dài hơn, vai rộng hơn. Người già hơi khom.
- **FR-002**: Nhân vật PHẢI có tuỳ chọn kiểu áo gồm hoodie (mặc định, như hiện nay), áo len cổ tròn, cardigan mở có cúc, và váy.
- **FR-003**: PHẢI có kiểu tóc hói đỉnh với tóc hai bên và sau gáy.
- **FR-004**: Các phép tính vị trí bàn tay, đầu và hông mà phim dùng để đặt đồ vật, đặt người ngồi PHẢI trả đúng vị trí theo dáng mới.
- **FR-005**: Phim không dùng tuỳ chọn mới PHẢI vẽ y hệt từng điểm ảnh và giữ nguyên dấu bộ dựng.
- **FR-006**: Bảng mẫu coin-flip-sheet PHẢI dùng các tuỳ chọn mới cho MOM, GRANDPA, REX, được vẽ lại trên Board của app, và Claude soi lại trước khi gửi chủ xưởng. Phim coin-flip không bị sửa.

### Key Entities

- **Dáng (build)**: trẻ, người lớn, người già. Quyết định tỉ lệ đầu, thân, chân, vai.
- **Kiểu áo (top)**: hoodie, áo len, cardigan, váy, và vest (đã có).
- **Kiểu tóc**: thêm kiểu hói cho người già.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trên bảng xếp hàng, người lớn cao 1,25–1,4 lần trẻ 12 tuổi, và bán kính đầu ≤ đầu trẻ (đo trên ảnh).
- **SC-002**: 100 % các phim Remotion hiện có giữ nguyên dấu bộ dựng, và một nhân vật mẫu không dùng tuỳ chọn mới vẽ trùng 100 % điểm ảnh.
- **SC-003**: Trên các bảng mẫu mới, Claude không còn lỗi chặn nào trong các mục "ours" và "contact" của MOM, GRANDPA, REX.
- **SC-004**: Chủ xưởng gọi đúng trẻ và người lớn trên bảng xếp hàng ở lần xem đầu, và duyệt hoặc ghi chú trên Board của app.

## Assumptions

- Chỉ áp cho bộ dựng Remotion. Rig After Effects không đổi.
- Đi theo cách của specs/072: chỉ chèn dòng có đánh dấu vào rig, để phim cũ tính dấu như trước; hoặc đặt phần mới ở tệp riêng.
- Lỗi sofa quá cao (chân treo khi ngồi thẳng) là lỗi của bối cảnh, để sang bước bảng bối cảnh, không thuộc spec này.
- Phim coin-flip chỉ đổi sang dáng mới khi chủ xưởng duyệt bảng mẫu; việc đó làm ở luồng làm phim, không thuộc spec này.
