# Feature Specification: Agent duyệt (reviewer) cho quy trình phim trên app

**Feature Branch**: `077-reviewer-agent`

**Created**: 2026-12-19

**Status**: Draft

**Input**: User description: "Agent duyệt cho quy trình phim trên app: khi một bước gửi yêu cầu duyệt, một agent độc lập (một lượt Claude Opus riêng, không thấy lý lẽ của người làm) xem như người xem và chấm theo bảng kiểm kỹ thuật, UI/UX, tay nghề làm video; tự duyệt khi đạt, ghim ghi chú gửi Claude sửa khi thấy lỗi, hỏi chủ xưởng khi nghi. Trừ việc tốn credit, miễn luật qc, merge. Chủ xưởng bật/tắt, huỷ duyệt bất kỳ lúc nào. Tối đa 2 lần gửi ghi chú rồi chuyển chủ xưởng. Thử thật trên coin-flip đến master."

## Bối cảnh

- Quy trình phim Remotion đầy đủ (specs/076) có 10 bước, phần lớn duyệt theo phần. coin-flip (972 s, 315 shot, 15 phần) cần khoảng 45 lần duyệt; mỗi lần chủ xưởng phải mở app, xem, bấm. Đây là chỗ chậm nhất khi chạy trọn một phim.
- Claude làm phim không được tự duyệt (người làm chấm bài của mình thì dễ bỏ lỗi). Xưởng đã có tiền lệ tự duyệt có kiểm soát: phim What If `--by claude-auto` (specs/048), và bảng tự soi 11/15 mục của Board.
- Chủ xưởng chốt ngày 2026-12-19: agent duyệt được quyền "tự duyệt + hỏi khi nghi"; mục tiêu là chạy trọn quy trình chuẩn nhanh hơn.

## Clarifications

### Session 2026-12-19

- Q: Agent được quyền đến đâu? → A: Tự duyệt khi đạt (ghi người duyệt là reviewer, kèm lý do), ghim ghi chú gửi Claude sửa khi thấy lỗi, hỏi chủ xưởng khi nghi. Chủ xưởng vẫn duyệt lại hoặc huỷ được bất kỳ lúc nào.
- Q: Bước nào agent được tự duyệt? → A: Mọi bước của quy trình phim, để chạy trọn quy trình nhanh; trừ việc tốn credit, việc miễn luật qc và merge PR, luôn là của chủ xưởng.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bước đạt thì agent tự duyệt (Priority: P1)

Chủ xưởng bật agent duyệt cho một phim. Khi Claude gửi một bước để duyệt (ví dụ Camera các cảnh của phần C02), agent duyệt xem ảnh, ảnh lật, video, số đo và lời mô tả như một người xem, chấm từng mục của bảng kiểm cho bước đó, và nếu mọi mục đạt thì duyệt. Quy trình đi tiếp mà chủ xưởng không phải bấm gì.

**Why this priority**: Đây là toàn bộ giá trị: bớt các lần chủ xưởng phải tự duyệt.

**Independent Test**: Bật agent trên một phim thử, gửi một bước sạch; bước được duyệt trong vài phút, sổ duyệt ghi người duyệt là reviewer, kèm điểm từng mục và lý do; bước tiếp theo được Claude làm tiếp.

**Acceptance Scenarios**:

1. **Given** agent bật và một bước gửi duyệt, mọi mục đạt, **When** agent xem xong, **Then** bước được duyệt, ghi "by reviewer" cùng bảng điểm, và việc tiếp tục như khi chủ xưởng duyệt.
2. **Given** bước đã được agent duyệt, **When** chủ xưởng mở trang việc, **Then** thấy bước đó ghi "Approved by reviewer" và đọc được nhận xét từng mục.
3. **Given** agent đang tắt cho phim hoặc cho bước đó, **When** bước gửi duyệt, **Then** agent không làm gì; yêu cầu chờ chủ xưởng như trước.

---

### User Story 2 - Thấy lỗi thì agent ghim ghi chú cho Claude sửa (Priority: P1)

Agent thấy lỗi sửa được (một shot máy lệch lời, động tác đọc sai, khung tối, cắt nhảy hình, chữ đè, tiếng lệch hình). Agent ghim ghi chú đúng chỗ (cảnh, shot, khung, giây) như chủ xưởng vẫn ghim, rồi gửi cho Claude sửa. Claude sửa và gửi lại; agent xem lại vòng mới.

**Why this priority**: Không có vòng này thì agent chỉ còn duyệt hoặc hỏi, lỗi nhỏ sẽ dồn về chủ xưởng.

**Independent Test**: Gửi một bước có một lỗi cố ý; agent ghim ghi chú đúng shot, Claude sửa, vòng sau agent duyệt.

**Acceptance Scenarios**:

1. **Given** một bước có lỗi sửa được, **When** agent xem, **Then** có ghi chú ghim đúng mục, ghi người viết là reviewer, và bước được gửi lại cho Claude.
2. **Given** agent đã gửi ghi chú 2 lần cho cùng một bước mà vẫn còn lỗi, **When** vòng thứ 3 tới, **Then** agent không gửi nữa mà chuyển cho chủ xưởng, kèm tóm tắt các lỗi còn lại.

---

### User Story 3 - Nghi thì agent hỏi chủ xưởng (Priority: P1)

Có những điều agent không nên tự quyết: khẩu vị, nội dung, giọng điệu, một lựa chọn sáng tạo có hai cách đều được, hoặc agent không đủ chắc (không mở được video, số đo thiếu). Agent để bước chờ chủ xưởng và viết câu hỏi ngắn, rõ, có lựa chọn và đề xuất, ngay trên trang duyệt.

**Why this priority**: Giữ quyền quyết định chuyện khẩu vị cho chủ xưởng; tránh agent duyệt bừa.

**Independent Test**: Gửi một bước có điểm khẩu vị; agent không duyệt, trang duyệt có câu hỏi của agent; chủ xưởng trả lời bằng cách duyệt hoặc ghi chú như thường.

**Acceptance Scenarios**:

1. **Given** agent nghi ở một mục, **When** xem xong, **Then** bước vẫn chờ, trang duyệt hiện "Reviewer asks" với câu hỏi, các lựa chọn và đề xuất của agent, cùng các mục agent đã thấy đạt.
2. **Given** chủ xưởng có câu hỏi đang chờ, **When** chủ xưởng duyệt hoặc gửi ghi chú, **Then** quyết định của chủ xưởng được dùng, agent không chen vào vòng đó.

---

### User Story 4 - Chủ xưởng kiểm soát (Priority: P2)

Chủ xưởng bật/tắt agent cho từng phim và cho từng bước, xem mọi quyết định của agent, và huỷ một lần duyệt của agent (bước trở lại chờ duyệt, các bước sau đánh dấu cần làm lại theo luật sẵn có).

**Why this priority**: Tự duyệt chỉ chấp nhận được khi chủ xưởng thấy và đảo lại được.

**Independent Test**: Huỷ một lần duyệt của agent trên trang việc; bước về trạng thái chờ duyệt, nhật ký ghi lại; tắt agent cho bước Video thì video gửi duyệt chờ chủ xưởng.

**Acceptance Scenarios**:

1. **Given** một bước do agent duyệt, **When** chủ xưởng bấm "Undo reviewer approval", **Then** bước trở lại chờ duyệt của chủ xưởng và agent không tự duyệt lại bước đó cho tới khi nội dung đổi.
2. **Given** chủ xưởng đã tự duyệt hay gửi ghi chú một bước, **When** agent xem cùng lúc, **Then** quyết định của chủ xưởng thắng; agent bỏ kết quả của mình.

---

### User Story 5 - Chạy trọn coin-flip đến master (Priority: P2)

Với agent bật, coin-flip đi tiếp từ Actions qua Camera, Board và Video của 15 phần, Sound, Master tới Publish; chủ xưởng chỉ trả lời các câu hỏi của agent, các chỗ tốn credit và xem bản master.

**Why this priority**: Kiểm chứng quy trình chuẩn chạy trọn được.

**Independent Test**: coin-flip có master trong `out/` và mọi bước được duyệt; đếm số lần chủ xưởng phải bấm.

### Edge Cases

- Bước cần chi tiền (giọng, nhạc, tiếng ElevenLabs) hoặc cần miễn một luật qc: agent không bao giờ duyệt; bước chờ chủ xưởng, agent chỉ ghi nhận xét.
- Kiểm tự động (qc, camcheck, selfcheck, lệch lời máy) còn lỗi chặn: agent không duyệt được (luật sẵn có chặn), chỉ gửi ghi chú hoặc hỏi.
- Agent lỗi giữa chừng (hết hạn mức, mạng, không đọc được tệp): bước chờ chủ xưởng, trang duyệt ghi "Reviewer could not finish: …".
- Nội dung đổi trong lúc agent đang xem: kết quả của agent bị bỏ (dấu nội dung không khớp), agent xem lại bản mới.
- Hai yêu cầu duyệt cùng lúc trên một việc: agent xem lần lượt từng cái.
- Yêu cầu dạng câu hỏi (`question`) của Claude gửi chủ xưởng: agent không trả lời thay; chỉ chủ xưởng trả lời.
- Agent tắt giữa chừng: kết quả đang xem vẫn được ghi như nhận xét nhưng không duyệt.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Agent duyệt PHẢI là một lượt Claude riêng (mô hình Opus), không dùng chung hội thoại với Claude làm phim, không đọc nhật ký hay lý lẽ của người làm; chỉ nhận yêu cầu duyệt, tệp của bước và bảng kiểm.
- **FR-002**: Agent PHẢI xem bằng chứng như người xem: mở ảnh, ảnh lật, khung đầu/cuối, video có tiếng (qua khung trích và số đo tiếng), số đo và lời mô tả của bước; không được chấm chỉ từ văn bản tóm tắt.
- **FR-003**: Mỗi bước có bảng kiểm riêng gồm ba nhóm: kỹ thuật (số đo, kiểm tự động, tệp đủ), UI/UX của trang duyệt (hiện đúng, đủ, đọc được), tay nghề làm video (nhịp, cắt, máy quay, diễn xuất, liên tục, ánh sáng, âm thanh). Bảng kiểm ghi trong tệp, sửa được không cần sửa code.
- **FR-004**: Kết quả của agent là một trong ba: duyệt (mọi mục đạt), ghi chú (có lỗi sửa được), hỏi (nghi hoặc khẩu vị). Mỗi mục có điểm đạt/trượt/không chắc và một câu lý do.
- **FR-005**: Khi duyệt, PHẢI dùng đúng đường duyệt sẵn có (cùng kiểm, cùng cổng, cùng dấu nội dung), người duyệt ghi là `reviewer`; nếu kiểm sẵn có từ chối thì agent không duyệt được.
- **FR-006**: Khi ghi chú, PHẢI dùng đúng loại ghi chú của bước (cảnh/shot/khung/giây), người viết là `reviewer`, rồi gửi cho Claude như "Send notes to Claude".
- **FR-007**: Tối đa 2 lần agent gửi ghi chú cho cùng một bước; lần thứ 3 chuyển chủ xưởng với tóm tắt lỗi còn lại.
- **FR-008**: Agent KHÔNG BAO GIỜ duyệt: việc tốn credit (giọng, nhạc, tiếng ElevenLabs), miễn luật qc, câu hỏi của Claude gửi chủ xưởng, merge.
- **FR-009**: Chủ xưởng bật/tắt agent theo phim và theo bước; mặc định tắt với phim cũ, có ô bật khi tạo phim Remotion đầy đủ.
- **FR-010**: Quyết định của chủ xưởng luôn thắng; nếu chủ xưởng đã quyết một yêu cầu thì kết quả của agent cho yêu cầu đó bị bỏ.
- **FR-011**: Chủ xưởng huỷ được một lần duyệt của agent; bước trở lại chờ chủ xưởng; agent không tự duyệt lại bước đó cho tới khi nội dung đổi.
- **FR-012**: Trang duyệt PHẢI hiện nhận xét của agent: kết quả, bảng điểm từng mục, câu hỏi (có lựa chọn và đề xuất), và "Approved by reviewer" trên bước đã duyệt.
- **FR-013**: Mọi quyết định của agent ghi vào sổ duyệt của phim (ai, lúc nào, bảng điểm, dấu nội dung) để xem lại.
- **FR-014**: Agent lỗi hoặc không chắc về bằng chứng thì không duyệt; bước chờ chủ xưởng kèm lý do.
- **FR-015**: Lượt gọi của agent tính vào hạn mức Claude như các lượt khác của việc; không dùng khoá API dự phòng ngoài cách xưởng đang dùng.

### Key Entities

- **Reviewer verdict**: yêu cầu duyệt, bước, dấu nội dung đã xem, kết quả (approve/notes/ask), các mục `{id, group, result: pass|fail|unsure, why}`, câu hỏi `{text, options[], recommend}`, lúc, vòng.
- **Reviewer settings**: theo phim: bật/tắt, các bước được phép; số vòng ghi chú đã gửi theo bước.
- **Checklist**: theo bước, các mục theo ba nhóm, cách xem bằng chứng cho từng mục.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Với agent bật, số lần chủ xưởng phải tự bấm duyệt hoặc gửi ghi chú để coin-flip đi từ Actions tới master giảm ít nhất 70 % so với không bật (từ khoảng 45 xuống ≤ 13).
- **SC-002**: Một bước sạch được agent duyệt trong vòng 10 phút kể từ khi gửi.
- **SC-003**: Trên một bộ thử có lỗi cố ý (máy lệch, khung tối, cắt nhảy hình, động tác sai, tiếng lệch hình), agent bắt được ≥ 80 % lỗi và không duyệt bước nào còn lỗi chặn.
- **SC-004**: 100 % bước tốn credit hoặc cần miễn luật không bao giờ được agent duyệt.
- **SC-005**: Chủ xưởng đọc được lý do của mọi lần agent duyệt và huỷ được trong ≤ 2 lần bấm.

## Assumptions

- Agent chạy trong worker của app, cùng tài khoản Claude của chủ xưởng; dùng mô hình Opus như mọi lượt Claude của xưởng.
- Agent xem video qua khung trích và số đo (như Board, Camera, qc đã làm), không cần nghe bằng mô hình; không đưa tiếng Sonniss vào bất kỳ mô hình nào.
- Bảng kiểm khởi đầu lấy từ luật sẵn có: 15 mục Board, 11 điểm What If, luật Camera (lời ↔ đo), luật cắt (180°, 30°), cổng chuyển động, luật âm thanh (giọng ≥ 3 dB, tiếng sau từ 4–6 khung), và mục UI/UX của trang duyệt.
- Chỉ áp dụng cho phim trên app (có worker); luồng chat không đổi.
