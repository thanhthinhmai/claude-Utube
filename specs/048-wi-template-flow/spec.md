# Feature Specification: Luồng What If theo template 8 bước

**Feature Branch**: `048-wi-template-flow`
**Created**: 2026-12-02
**Status**: Draft
**Mức quy trình**: Nhẹ
**Input**: "Luồng What If Remotion làm đúng template what-if-animation 8 bước (Script 7 nhịp → Voice → Shot list → Storyboard ảnh tĩnh → Self-check 11 điểm → Animate + motion grid → Sound + mixcheck → Master −14 LUFS + báo credits). Tự chạy hết từ một câu đề, điểm duyệt Script/Shots/Mix tự duyệt mặc định nhưng vẫn chặn cứng ở qc và self-check 11 điểm. Mặc định 15–25 s; phim dài ghép nhiều phần. Đưa references gốc vào git; render chặn khi chưa có self-check đạt cho đúng bản ảnh hiện tại; film-make có mục What If Remotion 8 bước; báo credits ElevenLabs khi giao. Không sửa tools/remotion/wi/."

## Bối cảnh

Xưởng đã có code của skill What If gốc (bộ dựng `tools/remotion/kit/`, 8 bước `tools/remotion/wi/`, specs/044). Phần tri thức của skill (công thức 7 nhịp, bảng tự soi 11 điểm, kiểm chuyển động, âm thanh, bẫy) chỉ nằm trong `films/whatif-dark/wi-skill/references/`, ngoài git, và luồng làm phim không bắt đọc nó. Kết quả: phim What If của xưởng có thể bỏ qua bước soi ảnh tĩnh — đúng bước mà template gọi là quan trọng nhất.

Người dùng chốt ngày 2026-12-02: (1) tự chạy hết từ một câu đề, điểm duyệt tự duyệt, báo cuối; (2) mặc định 15–25 s như template.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một câu đề ra một tập What If hoàn chỉnh (Priority: P1)

Chủ xưởng gõ một câu, ví dụ "Làm tập What If: nếu bạn không bao giờ phải ngủ?". Claude làm đủ 8 bước theo đúng thứ tự của template, chỉ dừng hỏi đồng ý credit ở bước Voice và Sound, và giao một video 15–25 s đã chuẩn âm lượng, kèm bảng storyboard, kết quả tự soi và số credit ElevenLabs đã dùng.

**Why this priority**: Đây là toàn bộ giá trị của template: một câu vào, một tập ra, chất lượng được giữ bằng bước soi ảnh tĩnh trước khi làm chuyển động.

**Independent Test**: Chạy luồng trên một đề mới; kiểm thư mục phim có kịch bản 7 nhịp 45–65 từ, dòng thời gian, bảng storyboard, tệp tự soi đạt cả 11 điểm cho mọi shot, video cuối 15–25 s ở −14 LUFS, và tin giao có số credit.

**Acceptance Scenarios**:

1. **Given** một câu đề, **When** Claude chạy luồng What If, **Then** các bước đi đúng thứ tự Script → Voice → Shot list → Storyboard → Self-check → Animate → Sound → Master, mỗi bước ra đúng tệp của nó trước khi sang bước sau.
2. **Given** điểm duyệt Script, Shots, Mix đang bật cho phim, **When** luồng chạy ở chế độ mặc định, **Then** Claude tự duyệt các điểm đó (ghi rõ là tự duyệt) và không dừng chờ người dùng.
3. **Given** tập đã master, **When** Claude giao, **Then** tin giao nêu độ dài, độ lớn âm thanh, số cắt mỗi phút ở đoạn mở, số credit ElevenLabs, và những điểm còn muốn sửa.

---

### User Story 2 - Không dựng video khi ảnh tĩnh chưa qua tự soi (Priority: P1)

Trước khi làm chuyển động hay dựng video, mọi shot phải có ảnh tĩnh đã được soi theo 11 điểm của template và đạt hết. Ảnh đổi sau lần soi thì kết quả soi cũ không còn giá trị.

**Why this priority**: Template coi bước này là mẹo quan trọng nhất; không có chốt chặn thì nó bị bỏ qua.

**Independent Test**: Trên một phim mẫu, thử dựng video khi (a) chưa có tệp tự soi, (b) có tệp tự soi nhưng một điểm trượt, (c) có tệp đạt nhưng ảnh một shot đã đổi sau đó; cả ba lần lệnh dựng đều từ chối và nói rõ shot nào, điểm nào. Khi tệp đạt và khớp ảnh hiện tại thì lệnh dựng chạy.

**Acceptance Scenarios**:

1. **Given** phim What If chưa có kết quả tự soi, **When** gọi lệnh dựng video toàn phim, **Then** lệnh từ chối và chỉ ra bước tự soi còn thiếu.
2. **Given** kết quả tự soi có điểm "trượt" ở shot S4, **When** gọi lệnh dựng, **Then** lệnh từ chối, nêu S4 và tên điểm trượt.
3. **Given** kết quả tự soi đạt nhưng code của shot S2 đã đổi sau lần soi, **When** gọi lệnh dựng, **Then** lệnh từ chối và nêu S2 cần soi lại.
4. **Given** kết quả tự soi đạt và khớp bản ảnh hiện tại, **When** gọi lệnh dựng, **Then** lệnh chạy như cũ.

---

### User Story 3 - Tri thức của template nằm trong xưởng (Priority: P2)

Công thức 7 nhịp, bảng tự soi 11 điểm, kiểm chuyển động, cách viết âm thanh và danh sách bẫy được lưu trong git của xưởng, cạnh bộ dựng, và skill làm phim trỏ đúng tới chúng ở từng bước.

**Why this priority**: Không có chúng thì luồng P1 không có luật để theo; nhưng đây là việc chép và nối, không tạo hành vi mới.

**Independent Test**: Trên một bản checkout sạch (không có `films/`), các tệp tri thức có mặt, nội dung trùng bản gốc, và mục What If của skill làm phim nhắc đúng tệp ở đúng bước.

**Acceptance Scenarios**:

1. **Given** một bản checkout sạch của xưởng, **When** mở thư mục tri thức What If, **Then** có đủ năm tệp formula, look, kit, sound, traps, ghi nguồn và giấy phép MIT.
2. **Given** skill làm phim, **When** đọc mục What If Remotion, **Then** thấy 8 bước theo thứ tự, mỗi bước nêu tệp tri thức phải đọc, lệnh phải chạy và điều kiện qua bước.

---

### Edge Cases

- Phim cần dài hơn 25 s: luồng làm từng phần 15–25 s với cùng nhân vật và bối cảnh rồi ghép ở cuối; mỗi phần vẫn qua tự soi riêng.
- Đề trùng một tập đã có của kênh What If: đổi năng lực hoặc luật như template yêu cầu, không làm lại tựa của kênh khác.
- Hết credit ElevenLabs hoặc chưa có khoá: dừng ở bước Voice hoặc Sound và báo, không tự đổi sang giọng khác khi người dùng chưa đồng ý.
- Dựng rơi về phần mềm thay vì GPU: dừng và báo như luật chung của xưởng.
- Shot được sửa sau khi đã dựng (Fix with Claude, `remotion fix`): shot đó phải soi lại trước khi dựng lại.
- Người dùng muốn tự duyệt từng điểm: bật lại điểm duyệt như phim thường; luồng chờ duyệt thay vì tự duyệt.
- Phim Remotion không theo phương pháp What If: chốt chặn tự soi không áp dụng, lệnh dựng chạy như cũ.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Xưởng PHẢI lưu trong git năm tệp tri thức của skill What If gốc (công thức 7 nhịp, nhìn và tự soi, bộ dựng, âm thanh, bẫy), nội dung chép nguyên, kèm ghi nguồn và giấy phép MIT trong `CREDITS`.
- **FR-002**: Skill làm phim PHẢI có mục "What If Remotion" mô tả 8 bước đúng thứ tự của template, mỗi bước nêu tệp tri thức cần đọc, lệnh cần chạy, tệp phải có và điều kiện qua bước.
- **FR-003**: Bước Script PHẢI theo công thức 7 nhịp, 45–65 từ, mỗi con số có cách tính và nguồn trong trường `science` của tập trước khi thu giọng.
- **FR-004**: Bước Shot list PHẢI đạt: đoạn mở ≥ 27 cắt mỗi phút, không shot tĩnh quá khoảng 3 s, không hai shot liền nhau trùng cả cỡ cảnh lẫn góc máy; Claude sửa điều bị báo trước khi vẽ.
- **FR-005**: Xưởng PHẢI có cách ghi kết quả tự soi của một phim What If: mỗi shot, mỗi điểm trong 11 điểm, "đạt" hoặc "trượt" kèm ghi chú, gắn với dấu của bản ảnh hoặc code shot lúc soi.
- **FR-006**: Lệnh dựng video toàn phim và lệnh dựng lại từng shot của phim What If PHẢI từ chối khi: chưa có kết quả tự soi; có điểm trượt; hoặc dấu của một shot khác dấu lúc soi. Lời từ chối nêu shot và điểm. Phim Remotion không theo phương pháp What If không bị ảnh hưởng.
- **FR-007**: Ở chế độ mặc định của luồng What If, các điểm duyệt Script, Shots, Mix PHẢI được Claude tự duyệt và ghi nguồn duyệt là tự động, không dừng chờ; người dùng bật lại chế độ chờ duyệt được theo từng phim.
- **FR-008**: Bước Animate PHẢI kiểm chuyển động bằng lưới khung hình theo bảng kiểm chuyển động của template (lấy đà, giữ nhịp, quán tính, không đứng yên quá khoảng 1 s, hành động rơi đúng từ trong khoảng 3 khung) trước khi sang Sound.
- **FR-009**: Bước Sound PHẢI qua kiểm trộn: mọi từ đang đọc to hơn tiếng và nhạc ít nhất 3 dB, trừ chỗ cố ý được ghi; tiếng minh hoạ một từ đặt ở khoảng lặng ngay sau từ đó.
- **FR-010**: Bước Master PHẢI cho video −14 LUFS, đỉnh dưới −1 dBTP, và một báo cáo có độ dài, độ lớn, nhịp cắt, credit ElevenLabs.
- **FR-011**: Khi giao tập, Claude PHẢI nêu số credit ElevenLabs đã dùng (đọc lại bộ đếm trước khi báo) cùng độ dài và điểm còn muốn sửa.
- **FR-012**: Độ dài mặc định của một tập là 15–25 s; phim dài hơn PHẢI được làm theo từng phần cùng nhân vật và bối cảnh, mỗi phần qua tự soi, rồi ghép.
- **FR-013**: Thư mục bước What If đã chép nguyên của xưởng KHÔNG ĐƯỢC sửa; hành vi mới đặt ở lớp bọc lệnh của xưởng.
- **FR-015**: Trước mỗi lệnh tốn credit ElevenLabs (giọng ở bước Voice, tiếng ở bước Sound), luồng PHẢI dừng, in ước tính credit và chỉ chạy khi người dùng đồng ý; đây là hai chỗ dừng duy nhất của chế độ tự chạy. Chạy lại phần đã cache (chỉ đổi khoảng nghỉ, mức tiếng) không tốn credit thì không hỏi.
- **FR-016**: Phim What If PHẢI được `qc plan` chấm theo nhịp What If (shot 0,7–3,2 s, lặng ≤ 40%, không luật cắt sau câu và shot câu cuối ≥ 2,5 s), không theo luật nhịp chung; phim khác giữ luật cũ. (Người dùng chốt 2026-12-02.)
- **FR-014**: PHẢI có test không cần mạng, không tốn tiền, cho chốt chặn tự soi (bốn trường hợp của User Story 2) và cho việc phim không theo phương pháp What If không bị chặn.

### Key Entities

- **Kết quả tự soi**: thuộc một phim; danh sách shot, mỗi shot có 11 điểm (mã điểm, đạt/trượt, ghi chú), dấu của shot lúc soi, thời điểm soi, người soi (Claude hay chủ xưởng).
- **Tệp tri thức What If**: năm tài liệu luật của template, nguồn và giấy phép.
- **Phương pháp của phim**: dấu cho biết phim Remotion theo phương pháp What If (bật chốt chặn và chế độ tự duyệt mặc định).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Từ một câu đề, một tập What If đi hết 8 bước với đúng hai lần hỏi người dùng (đồng ý credit giọng và credit tiếng), không thêm câu hỏi nào khác trừ khi hết credit hoặc thiếu khoá.
- **SC-002**: 100% lần dựng video của phim What If đều có kết quả tự soi đạt cả 11 điểm cho mọi shot, khớp đúng bản ảnh được dựng (kiểm bằng test bốn trường hợp).
- **SC-003**: Tập giao có độ dài 15–25 s, âm lượng −14 LUFS ± 1, đỉnh dưới −1 dBTP, đoạn mở ≥ 27 cắt mỗi phút.
- **SC-004**: 100% tin giao tập What If có số credit ElevenLabs.
- **SC-005**: Năm tệp tri thức có mặt và trùng nội dung bản gốc trên bản checkout sạch.
- **SC-006**: Các bộ test sẵn có (`tests/run.sh`, `tests/remotion/run.sh`, `tests/filmcheck/run.sh`) vẫn đạt.

## Assumptions

- Code của template đã có trong xưởng (specs/044); tính năng này chỉ thêm tri thức, chốt chặn tự soi, chế độ tự duyệt và hướng dẫn.
- Việc soi ảnh do Claude làm bằng mắt theo 11 điểm (giống template); xưởng chỉ lưu và kiểm kết quả, không tự chấm ảnh bằng máy.
- Ngôn ngữ của tập theo kênh hoặc theo yêu cầu (tiếng Việt được); công thức 7 nhịp và số từ áp dụng như nhau.
- Phương pháp What If cho phim Remotion được nhận ra từ cấu hình phim; phim AE theo phương pháp What If (specs/045) nằm ngoài tính năng này.
- Chi phí ElevenLabs của mỗi tập ngắn vài chục tới vài trăm credit.

## Clarifications

### Session 2026-12-02

- Q: Luồng tự chạy hay dừng ở điểm duyệt? → A: Tự chạy hết, điểm duyệt tự duyệt, báo cuối; vẫn chặn cứng ở qc và tự soi 11 điểm.
- Q: Độ dài mặc định? → A: 15–25 s như template; phim dài ghép nhiều phần.
- Q: Claude có được tự trả credit ElevenLabs không? → A: Luôn hỏi trước. Luồng dừng ở bước Voice và bước Sound, in ước tính credit và chờ người dùng đồng ý; đó là hai chỗ dừng duy nhất của luồng tự chạy (FR-015).
