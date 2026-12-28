# Feature Specification: Blender trong app

**Feature Branch**: `087-blender-in-app`

**Created**: 2026-12-28

**Status**: Draft, chờ người dùng duyệt

**Input**: Người dùng hỏi "Mày xây dựng workflow làm với blender trên app chưa?" (2026-12-28), rồi đồng ý cho viết spec này. Mức: **Đầy đủ** (đổi cách việc của app chạy, thêm hàng chờ dùng chung). Nền: specs/085 (ảnh nền Blender), specs/086 (nhân vật phẳng đứng trong bối cảnh 3D), specs/038 (Blender cho phim After Effects), specs/076 (quy trình đầy đủ trên app).

## Vấn đề

Phim kiểu "nhân vật phẳng trong bối cảnh 3D" hiện làm được từ chat. App xem và duyệt được phim này, nhưng khi Claude làm việc trong app mà cần dựng cảnh Blender thì lệnh dừng và bảo quay về chat. Vì vậy người dùng ghim ghi chú trên app xong vẫn không có cảnh mới, và chưa phim nào thuộc kiểu này đi hết quy trình trên app.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Claude dựng cảnh Blender ngay trong việc của app (Priority: P1)

Người dùng bấm làm phim trên app. Khi tới bước cần cảnh 3D, Claude tự dựng, trang việc hiện đang dựng cảnh nào, xong bao nhiêu cảnh. Ảnh về đúng bản phim của app, các bước sau dùng luôn. Người dùng không phải mở chat.

**Why this priority**: đây là chỗ đang chặn; thiếu nó thì mọi phần khác vô dụng.

**Independent Test**: từ app, cho một việc dựng hai cảnh của "Bánh cô Ba" chưa có ảnh; hai cảnh hiện ở Board mà không gõ lệnh nào ngoài app.

**Acceptance Scenarios**:

1. **Given** phim trên app có cảnh 3D chưa có ảnh và máy có Blender cùng GPU, **When** việc của app tới bước cần hình, **Then** các cảnh thiếu được dựng, trang việc hiện tiến độ, bước đó đi tiếp với ảnh mới.
2. **Given** các cảnh đã dựng và không đổi gì, **When** việc của app chạy lại bước đó, **Then** không cảnh nào bị dựng lại.
3. **Given** bộ kiểm cảnh báo lỗi (ví dụ tay không chạm vật), **When** Claude xin dựng, **Then** không dựng, lỗi về tới Claude kèm cách sửa, giống khi làm từ chat.
4. **Given** cùng một cảnh, **When** dựng từ chat và dựng từ app, **Then** hai bộ ảnh giống nhau (theo SC-002).

---

### User Story 2 - Ghim ghi chú, chỉ cảnh đó được dựng lại (Priority: P1)

Người dùng xem Board hoặc video từng phần trên app, ghim "tay cô Ba chưa chạm khay" vào một cảnh rồi bấm "Send notes to Claude". Claude sửa đúng cảnh đó, chỉ cảnh đó được dựng lại, bản mới hiện lên app để duyệt.

**Why this priority**: người dùng làm việc với phim chủ yếu bằng ghi chú; đây là lý do cần app.

**Independent Test**: ghim một ghi chú trên một cảnh của phim đã có đủ ảnh; so ảnh các cảnh khác trước và sau.

**Acceptance Scenarios**:

1. **Given** phim đủ ảnh và một ghi chú trên cảnh S26, **When** gửi ghi chú, **Then** S26 có ảnh mới, ảnh mọi cảnh khác không đổi, lượt duyệt của các phần không dính S26 vẫn còn.
2. **Given** ghi chú làm đổi bối cảnh dùng chung cho nhiều cảnh, **When** Claude sửa, **Then** mọi cảnh dùng bối cảnh đó được dựng lại và Claude nói trước có bao nhiêu cảnh.
3. **Given** cảnh vừa sửa, **When** bản mới lên app, **Then** bản cũ còn giữ được một lượt để quay lại.

---

### User Story 3 - Dừng, chạy tiếp và lỗi đều rõ (Priority: P1)

Việc dựng lâu có thể bị ngắt: người dùng bấm dừng, tắt máy, GPU bận, Blender hỏng một cảnh. Người dùng luôn biết chuyện gì xảy ra và không mất phần đã xong.

**Why this priority**: dựng cả phim lâu, bị ngắt là chuyện thường; làm lại từ đầu hoặc ra khung trống thì không dùng được.

**Independent Test**: ngắt giữa chừng, chạy tiếp, đếm cảnh dựng lại; giả từng loại lỗi và đọc thông báo trên app.

**Acceptance Scenarios**:

1. **Given** đang dựng cảnh thứ 10 trong 20, **When** người dùng dừng việc, **Then** Blender của việc đó dừng, 9 cảnh đã xong còn nguyên; chạy tiếp thì bắt đầu từ cảnh dở.
2. **Given** một việc khác (phim khác, hoặc chat) đang dùng GPU để dựng, **When** việc này xin dựng, **Then** nó chờ, trang việc nói đang chờ gì, và tự chạy khi tới lượt.
3. **Given** máy chưa có Blender, không có GPU hoặc GPU không dùng được, **When** việc xin dựng, **Then** dừng trước khung đầu tiên và nói thiếu gì, sửa ở đâu; không dựng bằng CPU, không đổi sang cách vẽ khác.
4. **Given** Blender hỏng ở một cảnh, **When** lượt dựng kết thúc, **Then** app nêu tên cảnh và lý do; bước sau không chạy với ảnh thiếu.

---

### User Story 4 - Tạo phim kiểu này từ app (Priority: P2)

Ở trang New film, người dùng chọn kiểu "nhân vật phẳng trong bối cảnh 3D". App cho biết ngay máy này làm được không. Claude nhận phim và làm theo đúng quy trình của kiểu đó.

**Why this priority**: chưa có nó vẫn làm được bằng cách đưa phim từ chat lên app.

**Independent Test**: tạo một phim mới kiểu này từ app, đi tới bước Design và thấy bảng nhân vật cùng bối cảnh.

**Acceptance Scenarios**:

1. **Given** máy có đủ Blender và GPU, **When** người dùng tạo phim kiểu này, **Then** phim có đủ các bước duyệt như phim thường và bước Design có nhân vật, bối cảnh.
2. **Given** máy thiếu Blender, **When** mở New film, **Then** lựa chọn này khoá lại kèm lý do.
3. **Given** người dùng không chọn kiểu này, **When** tạo phim, **Then** mọi thứ như trước.

---

### User Story 5 - Ảnh nền Blender của phim thường (Priority: P2)

Phim Remotion chỉ dùng Blender làm ảnh nền (specs/085) cũng dựng được ảnh nền trong việc của app.

**Why this priority**: cùng một chỗ chặn, cùng cách mở; ít phim dùng hơn.

**Independent Test**: đổi một bối cảnh trên app, xem ảnh nền mới hiện ở Board.

**Acceptance Scenarios**:

1. **Given** phim có ảnh nền Blender và bối cảnh vừa đổi, **When** việc của app tới bước cần hình, **Then** chỉ ảnh nền đã cũ được dựng lại rồi bước đi tiếp.

### Edge Cases

- App tắt giữa lúc dựng rồi mở lại: không còn Blender chạy mồ côi; việc chạy tiếp được.
- Hai việc của cùng một phim cùng xin dựng: không ghi đè ảnh của nhau.
- Ổ đĩa sắp đầy: báo trước khi dựng, kèm dung lượng cần và còn. Cảnh của phim nghiệm thu chiếm khoảng 1,5 GB.
- Người dùng sửa phim từ chat trong khi app đang làm: giữ luật hiện có của `film pull` và `film push`, không bên nào đè bên nào im lặng.
- Phim bị xoá khi đang dựng: dừng lượt dựng, dọn tệp tạm của phim đó.
- Mở app từ máy khách: xem tiến độ và ghim ghi chú được; cảnh vẫn dựng trên máy chủ xưởng.
- Bối cảnh do Claude viết có lệnh đọc, ghi tệp ngoài chỗ của phim, gọi mạng hoặc mở chương trình: từ chối trước khi chạy.

## Requirements *(mandatory)*

### Functional Requirements

**Dựng trong việc của app**

- **FR-001**: Việc của app PHẢI dựng được cảnh 3D (specs/086) và ảnh nền (specs/085) của phim nó đang làm, không cần chat.
- **FR-002**: Chỉ cảnh thiếu ảnh hoặc có ảnh cũ được dựng. Luật "thế nào là cũ" PHẢI giống khi làm từ chat.
- **FR-003**: Bộ kiểm cảnh của specs/086 PHẢI chạy trước khi dựng trong app và chặn như ở chat. App KHÔNG ĐƯỢC tự miễn lỗi.
- **FR-004**: Ảnh dựng xong PHẢI vào đúng bản phim của app và chỉ thay ảnh cũ khi cảnh đã đủ khung.
- **FR-005**: Bản nháp ít khung PHẢI dùng được cho các bước chỉ cần ảnh lật; bước dựng video PHẢI đòi đủ khung.

**Hàng chờ GPU**

- **FR-006**: Mỗi lúc chỉ một lượt dựng nặng được dùng GPU, tính chung mọi phim, app và chat. Lượt sau PHẢI chờ và tự chạy khi tới lượt.
- **FR-007**: Giữa hai cảnh, lượt dựng dài PHẢI nhường cho lượt đang chờ, để một phim dài không chặn việc nhỏ của phim khác.
- **FR-008**: Lượt dựng của một việc đã dừng, hỏng hoặc bị xoá PHẢI rời hàng chờ, và Blender của nó PHẢI tắt. Chỉ tắt tiến trình do lượt đó mở.

**Người dùng thấy gì**

- **FR-009**: Trang việc PHẢI hiện: số cảnh xong trên tổng số, cảnh đang dựng, đang chờ gì, và thời gian còn lại ước tính khi đã đo được ít nhất một cảnh.
- **FR-010**: Lỗi PHẢI nêu cảnh, lý do và cách sửa bằng lời dễ hiểu. Không ra khung trống, không im lặng đổi cách vẽ.
- **FR-011**: Trang cài đặt của app PHẢI cho biết Blender có hay không, phiên bản và GPU dùng để dựng.
- **FR-012**: Khi máy không đáp ứng (không phải Windows có GPU NVIDIA, xưởng nhóm, thiếu Blender), app PHẢI nói rõ và không tạo việc chắc chắn hỏng.

**Ghi chú và duyệt**

- **FR-013**: Ghi chú trên Design, Board, Animatic hoặc video từng phần của phim kiểu này PHẢI tới Claude kèm cảnh nó nhắm tới; Claude dựng lại các cảnh bị ảnh hưởng và gửi duyệt lại.
- **FR-014**: Lượt duyệt của các phần không đổi hình PHẢI giữ nguyên.
- **FR-015**: Agent duyệt (specs/077) PHẢI xem được hình của các cảnh này như phim khác. Tính năng này không thêm quyền nào cho agent duyệt.

**An toàn và tương thích**

- **FR-016**: Lượt dựng PHẢI chỉ chạy code của xưởng và code bối cảnh của phim đó, chỉ ghi vào chỗ làm việc của phim đó. Code bối cảnh có lệnh vượt phạm vi này PHẢI bị từ chối trước khi chạy.
- **FR-017**: Việc trong app KHÔNG ĐƯỢC chạy lệnh tuỳ ý trên Windows qua đường dựng này; nó chỉ được xin dựng cảnh có tên của phim nó đang làm.
- **FR-018**: Phim không dùng Blender, phim After Effects có shot Blender, và cách dựng từ chat PHẢI cho kết quả như trước (shot Blender của phim After Effects trong việc của app vẫn chưa dựng được, như hiện nay).
- **FR-019**: Xưởng KHÔNG ĐƯỢC cài, tải hay đóng gói Blender (hiến pháp VII).
- **FR-020**: Trang New film PHẢI cho chọn kiểu phim này, mặc định tắt.
- **FR-021**: Bài hướng dẫn trong app PHẢI có phần làm phim kiểu này trên app.

### Key Entities

- **Lượt dựng**: phim, danh sách cảnh, nháp hay đủ khung, ai xin (việc của app hoặc chat), trạng thái (chờ, đang dựng, xong, hỏng, đã dừng), tiến độ, lỗi.
- **Hàng chờ GPU**: một hàng chung cho cả máy, giữ thứ tự các lượt dựng.
- **Cảnh**: đơn vị nhỏ nhất được dựng, dựng lại và báo tiến độ.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: "Bánh cô Ba" đi từ bước đầu đến bước cuối trên app, không gõ lệnh dựng nào ở chat. Dùng giọng miễn phí đang có của phim, không tốn credit.
- **SC-002**: 100 % cảnh dựng từ app giống bản dựng từ chat với cùng code: khác nhau không nhiều hơn hai lần dựng liên tiếp từ chat.
- **SC-003**: Một ghi chú trên một cảnh chỉ dựng lại cảnh đó: ảnh của các cảnh còn lại giống từng byte trước và sau.
- **SC-004**: Dựng từ app chậm hơn dựng từ chat không quá 10 % trên cùng các cảnh, khi không phải chờ.
- **SC-005**: Dừng giữa chừng rồi chạy tiếp thì không cảnh đã xong nào bị dựng lại; trong 10 giây sau khi dừng không còn Blender của việc đó.
- **SC-006**: Mỗi lỗi ở User Story 3 cho một thông báo nêu đúng nguyên nhân và cách sửa, và không tạo ra khung trống hay video thiếu cảnh.
- **SC-007**: Hai phim cùng xin dựng đều xong, không lần nào hỏng vì tranh GPU, trong 5 lần thử.
- **SC-008**: Mọi bộ test hiện có vẫn qua; các phim cũ không bị tính là "đã đổi".

## Ngoài phạm vi

- Dựng Blender trên macOS, trên máy khác hoặc trên cloud.
- Nhân vật 3D; phim trọn 8–10 phút; lưu kiểu phim này thành template.
- Nâng chất lượng hình của specs/086, kể cả tay và nhịp phim.
- Phát hành bộ cài mới: việc riêng, do người dùng quyết.

## Assumptions

- specs/086 đã nằm trong main (PR #113, gộp 2026-12-28).
- Máy đích là máy chủ xưởng hiện nay: Windows có WSL, GPU NVIDIA, Blender đã cài.
- Cầu nối Blender của specs/038 mới có hàng đợi và phần gửi; phần nhận trong app chưa làm (việc T053–T060 của 038 còn mở). 087 không làm nốt cầu nối đó, trừ khi kế hoạch chọn dùng nó.
- Người dùng vẫn là người duyệt cuối. Nghiệm thu SC-001 được dùng agent duyệt cho các bước giữa nếu người dùng bật.
