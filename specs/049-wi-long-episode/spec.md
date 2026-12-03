# Feature Specification: Tập What If dài, một phim nhiều chương

**Feature Branch**: `049-wi-long-episode`
**Created**: 2026-12-02
**Status**: Draft
**Mức quy trình**: Đầy đủ
**Input**: "Phim What If dài (tới ~10 phút) theo template what-if-animation: tập đầy đủ 7 nhịp, kết 'Phần 1'. Một phim, nhiều chương. Kịch bản chia chương theo 7 nhịp; giọng đọc theo chương, sửa một chương chỉ đọc lại chương đó, báo ước tính credit trước; luật nhịp riêng cho phim dài (đoạn mở nhanh, phần sau chậm khoảng một nửa, giữ tới ~12 s khi có hành động); storyboard và tự soi 11 điểm theo chương, render chặn tới khi mọi chương đạt; nhạc nền đủ dài, đổi theo chương, không lặp lộ; render GPU, sửa vài shot chỉ dựng lại shot đó; master −14 LUFS; báo cáo giao có độ dài, cắt/phút đoạn mở và phần sau, credit. Không sửa tools/remotion/wi/, tự duyệt điểm duyệt, hai chỗ hỏi credit, GPU bắt buộc, không đưa Sonniss vào AI."

## Bối cảnh

Spec 048 đưa luồng What If 8 bước của template vào xưởng với tập mặc định 15–25 s, và ghi rằng phim dài phải làm theo từng phần (FR-012 của 048) nhưng chưa xây phần đó. Template ghi rằng tập đầy đủ của thể loại dài 7–10 phút, đi đủ 7 nhịp, đoạn mở chạy nhanh gấp đôi phần còn lại, có shot giữ tới khoảng 12 s nhưng luôn có hành động bên trong (`tools/remotion/refs/formula.md`, `look.md`).

Phim thử 26,5 s (whatif-nghe-y-nghi, 2026-12-02) cho thấy các chỗ sẽ vướng khi dài ra: luật nhịp What If chặn mọi shot trên 3,2 s; giọng đọc một lượt cho cả tập; một bảng storyboard và một bảng tự soi cho mọi shot; một đoạn nhạc 17 s cho cả tập.

Người dùng chốt ngày 2026-12-02: làm thẳng tập 10 phút; **một phim, nhiều chương** (không chia thành nhiều phim con); commit 048 rồi làm 049 trên nhánh của 048.

## Clarifications

### Session 2026-12-02

- Q: Nhạc nền cho tập 10 phút lấy từ đâu? → A: Sinh bằng ElevenLabs theo tâm trạng: 3–4 đoạn dài (vui, tò mò, tối/căng, cao trào), mỗi đoạn 60–120 s, dùng lại cho các chương cùng tâm trạng, nối bằng chuyển mượt; lưu vào thư viện để các tập sau dùng lại; hỏi credit trước ở bước Sound.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Một câu đề ra một tập What If dài hoàn chỉnh (Priority: P1)

Chủ xưởng gõ "Làm tập What If dài 10 phút: nếu bạn …". Claude làm một phim duy nhất, chia chương theo 7 nhịp của template, đi đủ 8 bước như tập ngắn, chỉ dừng hỏi credit ở Voice và Sound, và giao một video 7–10 phút đã chuẩn âm lượng kèm storyboard và kết quả tự soi theo từng chương.

**Why this priority**: Đây là thứ người dùng yêu cầu; mọi story khác phục vụ nó.

**Independent Test**: Chạy luồng trên một đề mới với độ dài 10 phút; kiểm thư mục phim có kịch bản chia chương đủ 7 nhịp, một giọng liền, một dòng thời gian, storyboard và tự soi đạt cho mọi chương, video cuối 7–10 phút ở −14 LUFS, tin giao có số credit.

**Acceptance Scenarios**:

1. **Given** một câu đề và độ dài 10 phút, **When** Claude viết kịch bản, **Then** kịch bản có các chương gắn với 7 nhịp (mở giữa hành động, tiền đề và luật, phần vui, cái giá có số liệu thật, bị phát hiện, nguy hiểm, kết "Phần 1"), mỗi chương ghi nhịp, lời và nguồn của số liệu.
2. **Given** kịch bản đạt, **When** luồng chạy hết, **Then** chỉ có đúng hai lần dừng hỏi người dùng (credit Voice, credit Sound) và các điểm duyệt Script, Shots, Mix được tự duyệt, ghi rõ là tự duyệt.
3. **Given** tập đã master, **When** Claude giao, **Then** tin giao nêu độ dài, độ lớn âm thanh, số cắt mỗi phút ở đoạn mở và ở phần sau, số chương, số shot, số credit ElevenLabs và những điểm còn muốn sửa.

---

### User Story 2 - Giọng đọc theo chương (Priority: P1)

Giọng của cả tập được đọc từng chương nhưng nghe như một lượt liền, mốc từng từ đúng trên toàn tập. Sửa lời một chương thì chỉ chương đó được đọc lại và tính credit.

**Why this priority**: Tập 10 phút tốn khoảng 8–9 nghìn ký tự; đọc lại cả tập vì sửa một câu là lãng phí, và một lượt đọc có giới hạn ký tự.

**Independent Test**: Trên một tập có giọng đã đọc, đổi lời một chương rồi chạy lại bước Voice: bản ước tính chỉ tính ký tự của chương đó; các chương khác lấy lại từ bộ nhớ đệm; mốc từ của các chương sau dịch đúng theo độ dài mới.

**Acceptance Scenarios**:

1. **Given** kịch bản 10 phút chưa có giọng, **When** chạy bước Voice không kèm đồng ý, **Then** luồng in số ký tự từng chương, tổng ký tự và dừng, không gọi dịch vụ trả phí.
2. **Given** giọng đã đọc, **When** sửa lời chương 4 và chạy lại, **Then** chỉ chương 4 được đọc lại, ước tính chỉ có ký tự của chương 4.
3. **Given** các chương đã đọc, **When** ghép, **Then** chỗ nối giữa hai chương có khoảng nghỉ theo luật khoảng nghỉ của tập, không có tiếng click, và mốc từ của toàn tập tăng dần, khớp tiếng.

---

### User Story 3 - Nhịp phim dài (Priority: P1)

Bước kiểm kế hoạch chấm một tập What If dài theo nhịp của thể loại: đoạn mở nhanh như tập ngắn, phần sau chậm hơn, được giữ lâu nếu có hành động. Tập What If ngắn và mọi phim khác giữ luật hiện tại.

**Why this priority**: Không có luật này, kế hoạch của tập dài bị chặn (shot > 3,2 s) hoặc phải cắt vụn cả 10 phút, sai với thể loại.

**Independent Test**: Cho bước kiểm kế hoạch một dòng thời gian 10 phút có đoạn mở 90 s cắt nhanh và phần sau có shot 8–12 s: đạt. Cùng dòng thời gian nhưng đoạn mở chậm (dưới 27 cắt/phút) hoặc có shot dài hơn 12 s: không đạt, lỗi nêu shot và thời điểm.

**Acceptance Scenarios**:

1. **Given** tập What If dài, **When** kiểm kế hoạch, **Then** đoạn mở (90 s đầu) phải có ít nhất 27 cắt mỗi phút và shot 0,7–3,2 s; phần sau phải có ít nhất khoảng một nửa nhịp đó và không shot nào dài quá 12 s.
2. **Given** tập What If ngắn (≤ 60 s), **When** kiểm kế hoạch, **Then** luật nhịp What If hiện có (048) vẫn áp như cũ.
3. **Given** một shot phần sau dài trên 3,2 s, **When** soi chuyển động, **Then** shot đó phải có hành động thấy được trong mỗi khoảng khoảng 3 s (không đứng yên), nếu không thì không đạt.

---

### User Story 4 - Storyboard và tự soi theo chương (Priority: P2)

Với 150–200 shot, Claude xem, soi và sửa storyboard từng chương; bảng tự soi 11 điểm được tóm theo chương; render cả tập chỉ chạy khi mọi chương đạt.

**Why this priority**: Một bảng 200 ảnh không xem nổi; soi theo chương giữ được chất lượng của bước quan trọng nhất của template.

**Independent Test**: Trên một tập có 3 chương, tạo storyboard chương 2: chỉ ảnh của chương 2. Đánh dấu chương 1 và 3 đạt, chương 2 còn shot trượt: render từ chối và nêu chương, shot; sửa và đạt chương 2: render chạy.

**Acceptance Scenarios**:

1. **Given** một tập nhiều chương, **When** tạo storyboard cho một chương, **Then** ra một bảng chỉ gồm các shot của chương đó, có tên chương và nhịp.
2. **Given** bảng tự soi, **When** xem trạng thái, **Then** thấy từng chương đạt/chưa đạt và số shot trượt hay cũ của mỗi chương.
3. **Given** một chương chưa đạt, **When** render cả tập, **Then** bị từ chối với tên chương và các shot cần soi.

---

### User Story 5 - Nhạc nền theo chương (Priority: P2)

Nhạc nền phủ cả tập, đổi tâm trạng theo chương (vui ở phần vui, tối và căng ở cái giá, bị phát hiện, nguy hiểm), không nghe thấy một đoạn ngắn lặp đi lặp lại, chỗ đổi nhạc mượt.

**Why this priority**: Một đoạn nhạc 17 s cho 10 phút sẽ lặp lộ hoặc để trống; nhạc theo nhịp là một phần của thể loại.

**Independent Test**: Trên tập nhiều chương, bước Sound chạy thử (không tốn credit) liệt kê các đoạn nhạc theo chương và đoạn nào cần sinh; sau khi trộn, không đoạn nhạc nào được phát lặp nguyên văn quá 2 lần liên tiếp, chỗ đổi nhạc có chuyển mượt, và kiểm trộn vẫn đạt (tiếng và nhạc không sát giọng dưới 3 dB).

**Acceptance Scenarios**:

1. **Given** tập có các chương với tâm trạng, **When** chạy thử bước Sound, **Then** luồng in danh sách nhạc và tiếng cần sinh, cái đã có, ước tính credit, và dừng nếu cần sinh thêm.
2. **Given** nhạc đã có, **When** trộn, **Then** mỗi chương có nhạc đúng tâm trạng, chỗ đổi có chuyển mượt, không im bặt.

---

### User Story 6 - Sửa vài shot không dựng lại cả tập (Priority: P2)

Sau khi đã có bản dựng cả tập, sửa vài shot chỉ dựng lại các shot đó rồi ghép vào, rồi master lại.

**Why this priority**: Mỗi lần dựng cả tập khoảng 90 phút; sửa theo shot giữ vòng sửa ngắn.

**Independent Test**: Trên tập đã dựng, sửa hai shot và chạy sửa: chỉ khung của hai shot đó được dựng lại; video ra có cùng độ dài, phần còn lại giống từng khung.

**Acceptance Scenarios**:

1. **Given** tập đã dựng, **When** sửa S40 và S41, **Then** chỉ hai shot đó được dựng lại, tự soi của hai shot đó phải đạt trước.

### Edge Cases

- Kịch bản có chương vượt giới hạn ký tự một lượt đọc: luồng tự tách tại ranh giới câu trong chương, vẫn ghép liền.
- Đổi thứ tự hoặc thêm, bớt chương: các chương không đổi lời vẫn lấy từ bộ nhớ đệm; mốc từ và dòng thời gian tính lại.
- Dịch vụ giọng trả lỗi giữa chừng: các chương đã đọc được giữ; chạy lại chỉ đọc các chương còn thiếu.
- Hết credit giữa chừng: dừng, báo chương nào còn thiếu và số ký tự còn cần.
- Tập được yêu cầu dài 60 s–3 phút: vẫn là tập dài (chia chương, nhịp phim dài); dưới hoặc bằng 60 s là tập ngắn như 048.
- Dựng rơi về phần mềm thay vì GPU: dừng và báo như luật chung của xưởng.
- Một chương không có số liệu (ví dụ chương mở): không cần nguồn; chương "cái giá" bắt buộc có ít nhất một số liệu thật có nguồn.
- Âm thanh từ kho Sonniss: không bao giờ đưa vào mô hình AI nào, kể cả bản trộn thử.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Một tập What If dài PHẢI là một phim duy nhất, với kịch bản chia chương; mỗi chương ghi nhịp (1–7 của template), lời, và nguồn cho mọi số liệu.
- **FR-002**: Kịch bản tập dài PHẢI đi đủ 7 nhịp theo thứ tự của template và kết bằng "Phần 1" (hoặc câu hỏi để lại) ở nhịp 7; chương "cái giá" (nhịp 4) có ít nhất một số liệu thật có nguồn đã mở.
- **FR-003**: Giọng PHẢI được đọc theo chương và ghép thành một giọng liền với mốc từ đúng trên toàn tập; chương vượt giới hạn một lượt đọc được tách tại ranh giới câu.
- **FR-004**: Đọc lại PHẢI chỉ tính và đọc các chương có lời hoặc cài đặt giọng đổi; các chương khác lấy từ bộ nhớ đệm, không tốn credit.
- **FR-005**: Trước khi đọc, luồng PHẢI in số ký tự từng chương cần đọc, tổng ký tự và dừng; chỉ đọc khi người dùng đồng ý (giữ FR-015 của 048).
- **FR-006**: Bước kiểm kế hoạch PHẢI chấm tập What If dài theo nhịp phim dài: đoạn mở (90 s đầu) ≥ 27 cắt mỗi phút và shot 0,7–3,2 s; phần sau ≥ 13 cắt mỗi phút, shot 0,7–12 s; lặng không quá mức của What If (40%). Tập What If ≤ 60 s giữ luật của 048; phim khác giữ luật chung.
- **FR-007**: Soi chuyển động PHẢI báo mọi shot phần sau dài trên 3,2 s mà có khoảng hơn khoảng 3 s không có gì chuyển động thấy được.
- **FR-008**: Storyboard PHẢI tạo được theo từng chương (một bảng một chương, có tên chương và nhịp).
- **FR-009**: Bảng tự soi PHẢI tóm trạng thái theo chương; render cả tập PHẢI bị chặn khi bất kỳ chương nào chưa đạt, lỗi nêu chương và shot.
- **FR-010**: Nhạc nền PHẢI phủ từ lúc bắt đầu nhạc tới hết tập, đổi theo tâm trạng của chương, chuyển mượt ở chỗ đổi; không đoạn nhạc nào phát lặp nguyên văn quá 2 lần liên tiếp. Nhạc gồm 3–4 đoạn theo tâm trạng (vui, tò mò, tối/căng, cao trào), mỗi đoạn 60–120 s, sinh bằng dịch vụ đang dùng, lưu vào thư viện chung và dùng lại cho mọi chương cùng tâm trạng và cho các tập sau.
- **FR-011**: Bước Sound PHẢI có chạy thử liệt kê nhạc và tiếng cần sinh với ước tính credit, và dừng hỏi người dùng nếu cần sinh (giữ FR-015 của 048); chạy trên bộ nhớ đệm không hỏi.
- **FR-012**: Render cả tập PHẢI dùng GPU; sửa một số shot PHẢI chỉ dựng lại các shot đó rồi ghép theo khung.
- **FR-013**: Master PHẢI cho −14 LUFS, đỉnh dưới −1 dBTP; báo cáo giao PHẢI có độ dài, cắt mỗi phút đoạn mở và phần sau, số chương, số shot, credit ElevenLabs.
- **FR-014**: Mọi thay đổi PHẢI không sửa `tools/remotion/wi/` (bọc bên ngoài) và không sửa bộ dựng chung trong việc của một phim.
- **FR-015**: PHẢI có test không cần mạng, không tốn tiền cho: luật nhịp phim dài (đạt/không đạt), ghép giọng theo chương (mốc từ, bộ nhớ đệm, chỉ chương đổi), chặn render theo chương, và nhạc không lặp lộ.
- **FR-016**: Skill làm phim PHẢI có hướng dẫn tập What If dài: khi nào là tập dài, cách chia chương, thứ tự làm theo chương, hai chỗ hỏi credit.

### Key Entities

- **Tập dài (Long episode)**: một phim What If có độ dài yêu cầu trên 60 s; có danh sách chương, một giọng, một dòng thời gian, một bản dựng.
- **Chương (Chapter)**: một đoạn liên tục của tập, gắn với một nhịp của template; có mã, tên, nhịp, lời, nguồn số liệu, tâm trạng nhạc, và các shot thuộc nó.
- **Giọng chương (Chapter take)**: tiếng đọc của một chương với dấu theo lời và cài đặt; dùng lại khi dấu không đổi.
- **Nhịp phim dài (Long pace)**: ngưỡng nhịp cho đoạn mở và phần sau của tập dài.
- **Trạng thái tự soi theo chương**: tóm từ bảng tự soi theo shot, đạt khi mọi shot của chương đạt.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Từ một câu đề, luồng giao được một tập 7–10 phút với đúng hai lần dừng hỏi người dùng (credit Voice, credit Sound).
- **SC-002**: Tập giao có đoạn mở ≥ 27 cắt mỗi phút, phần sau ≥ 13 cắt mỗi phút, không shot nào dài quá 12 s, −14 LUFS ± 1, đỉnh dưới −1 dBTP.
- **SC-003**: Sửa lời một chương rồi đọc lại tốn không quá số ký tự của chương đó (cộng tối đa một câu nối nếu cần).
- **SC-004**: Mỗi chỗ nối giữa hai chương có khoảng nghỉ trong mức của luật khoảng nghỉ và không có lệch mốc từ quá 1 khung.
- **SC-005**: Sửa hai shot của tập đã dựng hoàn tất trong thời gian dưới 10% thời gian dựng cả tập.
- **SC-006**: 100% chương có storyboard và tự soi đạt trước khi bản dựng cả tập có tiếng được tạo.
- **SC-007**: Test không mạng của các phần mới đều đạt, cùng toàn bộ bộ test hiện có của xưởng.

## Assumptions

- Ranh giới tập ngắn/tập dài là 60 s độ dài yêu cầu; tập ngắn giữ nguyên luồng 048.
- Đoạn mở của tập dài là 90 s đầu (template: "first 90 s"); phần sau ≥ 13 cắt mỗi phút là "khoảng một nửa" của 27.
- Một tập 10 phút có khoảng 8–9 nghìn ký tự lời tiếng Việt; khoảng 10–20 chương; khoảng 150–200 shot.
- Nhân vật và bối cảnh dùng bộ dựng hiện có của xưởng (dàn có sẵn của template); nhân vật riêng của kênh là việc khác, ngoài spec này.
- Nhạc sinh bằng dịch vụ đang dùng cho tập ngắn (đã chốt, xem Clarifications); nếu dịch vụ giới hạn độ dài một đoạn dưới 60 s thì sinh nhiều đoạn cùng tâm trạng và nối.
- Giọng dùng cùng một giọng và cài đặt cho mọi chương của một tập.
- Làm phim thật bằng luồng này tốn credit và chỉ chạy sau khi người dùng đồng ý ở hai chỗ hỏi.
