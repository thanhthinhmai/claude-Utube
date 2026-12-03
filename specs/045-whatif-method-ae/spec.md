# Feature Specification: Phương pháp What If cho phim After Effects và Blender

**Feature Branch**: `045-whatif-method-ae`
**Created**: 2026-12-01
**Status**: Draft
**Input**: "Áp dụng phương pháp What If (đo bản gốc → viết quy tắc → nhân vật code một lần → storyboard ảnh tĩnh → tự soi ảnh như người xem → làm chuyển động sau cùng → âm thanh → master) cho bộ máy After Effects và shot/nền Blender: điểm duyệt Board, máy quay học từ Remotion, thế giới Blender theo luật, kit chuyển động, cổng chuyển động trung bình > 4, luật âm thanh, tệp bẫy."

## Bối cảnh

Phương pháp của skill What If (4 tài liệu người dùng gửi ngày 2026-12-01) gồm: đo bản gốc rồi viết luật; nhân vật là code, viết một lần; **dựng mọi shot thành ảnh tĩnh trước, tự soi như người xem, sửa xong mới làm chuyển động**; thế giới có phòng phối cảnh, ánh sáng từ vật nhìn thấy; chuyển động sau cùng; âm thanh cho mỗi hành động; chuẩn hoá −14 LUFS.

Luồng phim AE của xưởng đã có: học phong cách bằng đo, công thức kịch bản (`STRUCTURE.md`), rig nhân vật và điểm Cast, điểm Camera, Animatic, Sound, trộn −14 LUFS. Còn thiếu:
- Bước **tự soi ảnh tĩnh** trước khi làm chuyển động.
- Máy quay luôn có chuyển động sống như các phim Remotion của xưởng (đẩy có tốc độ ngay khung đầu, máy theo nhân vật, trôi tay cầm, rung theo va chạm).
- Luật dựng **thế giới** cho nền Blender.
- **Chuyển động trong khung** (đổi mặt qua chớp mắt, rung tắt dần, đám đông, hạt bụi).
- **Thước đo chuyển động** và ngưỡng của người dùng.

Số đo làm căn cứ (2026-12-01): cùng một cách đo (độ chênh độ sáng trung bình giữa hai khung liền nhau, ảnh xám 320×180, 30 khung/giây):

| | Trung bình | Khung đứng yên (< 0,3) | Trung vị theo shot | Shot yếu (< 1,5) |
|---|---|---|---|---|
| Mục tiêu người dùng: snowed-in v3, draw-real v2 | 4,35–4,41 | 0–2 % | 3,2–3,4 | ≤ 2/48 |
| 12 video mẫu bright-suburb | 1,86–2,73 | 16–24 % | 0,9–1,6 | ~60 % |

Ngưỡng > 4 là **luật của người dùng**, đè lên số đo video mẫu về *mức* chuyển động. Mọi thứ khác (nhịp cắt, độ dài shot, dáng vẻ) vẫn theo số đo video mẫu của phong cách. Chỉ học **cách làm** của What If, không lấy nhân vật, bối cảnh hay dáng vẻ của nó.

## Clarifications

### Session 2026-12-01

- Q: Cổng chuyển động áp cho bộ máy nào? → A: Phim After Effects, kể cả shot Blender trong phim đó (mặc định khi người dùng nói "ok làm đi"). Phim trang web và Remotion không đổi.
- Q: Nhịp cắt và độ dài shot theo đâu? → A: Theo số đo video mẫu của phong cách, không lấy số của What If.
- Q: Lấy gì từ What If? → A: Chỉ cách làm (quy trình, kỹ thuật máy và chuyển động); nhân vật, bối cảnh, câu chuyện là của xưởng.
- Q: Kiểu máy Remotion không có bằng chứng trong video mẫu có được dùng mặc định không? → A: Trôi tay cầm và đẩy chạy ngay bật mặc định cho mọi shot (độ lớn nhỏ, ghi "luật người dùng"); máy theo nhân vật và rung theo tiếng vẫn cần bằng chứng hoặc người dùng chọn.
- Q: Điểm nào trong 11 điểm Board là chặn, điểm nào chỉ nhắc? → A: Chặn 6: phối cảnh sai; vật lơ lửng hoặc thiếu bóng tiếp xúc; tay/mặt bị che hoặc nhân vật không nổi nhất khung; sai liền mạch với shot kề; hai shot kề trùng cỡ cảnh và góc máy; nhân vật không phải của mình. Nhắc 5: hiểu trong 1 giây, ánh sáng có nguồn, chiều sâu, đủ đồ vật, ít chữ.
- Q: Bản nháp Animatic trượt ngưỡng chuyển động thì chặn hay chỉ cảnh báo? → A: Chặn gửi duyệt Animatic khi bản nháp trượt bất kỳ ngưỡng nào (người dùng miễn được, có ghi lại); tầng 4 kiểm lại trên bản render.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Board: ảnh tĩnh mọi shot, tự soi trước khi làm chuyển động (Priority: P1)

Sau khi phương án máy quay được duyệt (Camera) và trước khi làm giọng (Voice), xưởng dựng **ảnh khung chính** của mọi shot của phim AE: nền thật (kể cả nền Blender), nhân vật thật ở tư thế khung chính, đúng khung máy, chưa có chuyển động. Claude xem từng ảnh như một người xem, chấm theo **bảng 11 điểm** (hiểu trong 1 giây, đổi cỡ cảnh với shot kề, ánh sáng có nguồn nhìn thấy, nhân vật nổi nhất khung, có chiều sâu, thế giới đủ đồ vật, phối cảnh đúng, biểu cảm khớp lời, liền mạch với shot kề, ít chữ, nhân vật là của mình), cộng các bẫy đã ghi. Lỗi ghi theo shot. Claude sửa và dựng lại ảnh đến khi không còn lỗi chặn, rồi gửi người dùng duyệt. Người dùng ghim ghi chú trên ảnh và gửi cho Claude như ở Cast. Chưa duyệt Board thì chưa làm giọng.

**Why this priority**: Tài liệu gọi đây là câu lệnh quan trọng nhất. Ảnh dựng trong vài giây, video trong vài phút; bắt lỗi trên ảnh rẻ hơn sau khi có giọng và Animatic. Phần này tự đứng được, chưa cần US2–US4.

**Independent Test**: Trên một phim AE thử có ≥ 8 shot, chạy Board. Mỗi shot có một ảnh khung chính và một bản chấm 11 điểm. Cài sẵn 3 lỗi (tay giơ bị che, đồ vật lơ lửng không bóng, hai shot kề cùng cỡ cảnh): cả 3 được ghi đúng shot, đúng mục. Voice bị từ chối khi Board chưa duyệt.

**Acceptance Scenarios**:

1. **Given** Camera đã duyệt, **When** chạy dựng Board, **Then** mỗi shot có một ảnh khung chính đúng khung máy đã chọn, nền thật, trong ≤ 15 giây mỗi shot. Shot Blender dùng plate thật của shot, không dùng ảnh thay thế.
2. **Given** ảnh Board đã có, **When** Claude soi, **Then** mỗi shot có kết quả 11 mục (đạt / lỗi kèm mô tả và vị trí). Shot có lỗi chặn không được gửi duyệt.
3. **Given** một lỗi đã sửa, **When** dựng lại, **Then** chỉ shot đó được dựng lại; kết quả cũ được giữ làm lịch sử lượt.
4. **Given** Board chưa duyệt, **When** gọi làm giọng hoặc Animatic, **Then** lệnh từ chối và nêu điểm còn thiếu.
5. **Given** người dùng ghim ghi chú trên ảnh và gửi cho Claude, **When** Claude sửa xong, **Then** mỗi ghi chú có câu trả lời và ảnh mới, như luồng ghi chú của Cast.
6. **Given** phim AE làm trước tính năng này, **When** mở phim, **Then** Board hiện "không bật" và luồng cũ chạy như trước.

---

### User Story 2 - Máy quay kiểu Remotion trong phương án Camera (Priority: P2)

Ở điểm Camera, ngoài các kiểu đã có (đẩy, kéo, lia, đứng), mỗi phương án có thể dùng:
- **Đẩy chạy ngay**: có tốc độ ngay khung đầu, chậm dần về cuối.
- **Máy theo nhân vật**: tâm khung bám nhân vật, đường máy nhiều điểm.
- **Lớp trôi tay cầm**: trôi chậm, lặp lại đúng y hệt mỗi lần dựng, độ lớn theo từng shot.
- **Rung và chớp** neo vào các tiếng va chạm của shot.
- **Kéo để lộ**.

Máy của Blender vẫn đứng yên. Mọi chuyển động máy là 2D trên plate, và plate được dựng dư mép đủ cho đường máy.

**Why this priority**: Phần máy góp nhiều nhất vào mức chuyển động (đo trên snowed-in: shot có máy chạy 3,8 so với shot máy đứng 2,07). Video mẫu bright-suburb cũng đẩy máy ở mọi shot đo tin cậy, nên máy luôn chạy khớp bằng chứng.

**Independent Test**: Trên phim thử, chọn cho 4 shot bốn kiểu (đẩy chạy ngay, theo, trôi tay cầm, rung theo tiếng). Dựng hai lần: hai bản trùng khít từng khung. Đo trên bản dựng: shot đẩy chạy ngay có chuyển động ngay từ khung thứ 2; shot theo giữ nhân vật trong vùng giữa khung ≥ 90 % thời lượng; shot trôi có độ trôi đo được trong ±20 % độ lớn đã đặt; khung rung trùng mốc tiếng ±1 khung; không shot nào lộ mép nền.

**Acceptance Scenarios**:

1. **Given** một shot chọn "đẩy chạy ngay", **When** dựng, **Then** khung thứ 2 đã khác khung đầu do máy, và tốc độ giảm dần tới cuối shot.
2. **Given** một shot chọn "theo nhân vật", **When** nhân vật đi qua khung, **Then** tâm khung đi theo có độ trễ, nhân vật không ra khỏi vùng giữa khung.
3. **Given** lớp trôi tay cầm với độ lớn đặt cho shot, **When** dựng hai lần, **Then** hai bản giống hệt nhau (không ngẫu nhiên), và trôi không làm lộ mép nền.
4. **Given** shot có tiếng va chạm trong kế hoạch âm thanh, **When** bật rung theo tiếng, **Then** rung bắt đầu đúng mốc tiếng và tắt dần. Mốc tiếng đổi thì rung đi theo.
5. **Given** shot Blender có đường máy 2D, **When** dựng plate, **Then** plate đủ rộng cho cả đường máy cộng trôi, máy Blender đứng yên.
6. **Given** một phương án bất kỳ, **When** đưa phương án, **Then** lớp trôi tay cầm và kiểu đẩy chạy ngay đã bật sẵn với độ lớn nhỏ, ghi "luật người dùng". Người dùng tắt được theo shot.
7. **Given** phương án dùng máy theo nhân vật hoặc rung theo tiếng mà video mẫu không có bằng chứng, **When** đưa phương án, **Then** phương án ghi rõ "không có trong mẫu", và chỉ dùng khi người dùng chọn.

---

### User Story 3 - Thế giới Blender theo luật và chuyển động trong khung (Priority: P3)

Nền Blender của phim AE theo luật thế giới:
- Mọi nguồn sáng là vật nhìn thấy được (cửa sổ, đèn, ô cửa).
- Cảnh rộng có ≥ 20 đồ vật được dựng, mỗi vật đứng trên sàn có bóng tiếp xúc.
- Khoảng 1/3 số shot có tiền cảnh mờ tối.
- Nền có thể là **plate động với máy đứng yên** (bụi trong vệt sáng, đèn chập chờn, tuyết hay mưa ngoài cửa sổ).

Rig và cảnh AE có thêm chuyển động trong khung: đổi biểu cảm qua một cái chớp mắt; lấy đà, giữ, quá đà rồi lắng; rung tắt dần khi vật đáp hoặc bị va; đám đông tự thở, liếc, chớp theo hạt giống và cùng phản ứng một lúc; hạt nhỏ trong vệt sáng.

**Why this priority**: Tài liệu cho thấy thế giới (phòng phối cảnh, ánh sáng có nguồn) nâng chất lượng nhiều nhất trước khi làm chuyển động, và "luôn có gì đó chuyển động" là luật của thể loại. Phần này cần Board (US1) để kiểm.

**Independent Test**:
- Dựng một cảnh rộng Blender theo luật. Bản kiểm đếm được ≥ 20 đồ vật, 100 % vật đứng có bóng tiếp xúc, mọi nguồn sáng gắn với một vật trong cảnh.
- Một plate động máy đứng yên có độ chênh trung bình ≥ 0,5 mà không có điểm ảnh nền nào dịch chuyển do máy.
- Trên một shot AE thử có đổi biểu cảm: có đúng 2 khung nhắm mắt quanh mốc đổi. Có một cú đáp với quá đà rồi lắng trong ≤ 12 khung.

**Acceptance Scenarios**:

1. **Given** một cảnh rộng Blender, **When** chạy kiểm thế giới, **Then** báo số đồ vật, vật thiếu bóng, nguồn sáng không gắn với vật. Ở Board, vật thiếu bóng là lỗi chặn; thiếu đồ vật và nguồn sáng là nhắc.
2. **Given** một shot đổi biểu cảm, **When** dựng, **Then** mặt đổi qua chớp mắt, không biến hình dần.
3. **Given** một đám đông ≥ 6 người, **When** dựng, **Then** mỗi người có nhịp thở và liếc riêng, lặp lại đúng khi dựng lại; phản ứng chung xảy ra ở mốc đã đặt.
4. **Given** một plate động, **When** ghép vào shot AE, **Then** máy 2D của shot vẫn chạy đúng phương án Camera.

---

### User Story 4 - Thước đo và cổng chuyển động (Priority: P2)

Xưởng đo chuyển động của phim theo đúng cách trong bảng của người dùng: độ chênh độ sáng trung bình giữa hai khung liền nhau (ảnh xám 320×180, 30 khung/giây), cho ra bốn số:
- chuyển động trung bình cả phim;
- tỉ lệ khung đứng yên (< 0,3);
- trung vị theo shot của chuyển động trung bình mỗi shot;
- số shot yếu (trung bình shot < 1,5).

Đo trên bản nháp Animatic (đánh dấu shot yếu, kèm gợi ý, chặn gửi duyệt Animatic khi trượt) và kiểm lại ở tầng 4 trước khi giao phim AE. Ngưỡng: trung bình > 4; khung đứng yên ≤ 2 %; trung vị theo shot ≥ 3; shot yếu ≤ 5 % số shot (draw-real v2 có 2/44 vẫn đạt), và bản master có độ to −14 ± 1 LUFS, đỉnh ≤ −1 dBTP. Chỉ người dùng được miễn, và việc miễn được ghi lại. Bước học phong cách đo thêm bốn số này trên video mẫu để làm đối chiếu.

**Why this priority**: Đây là thước đo người dùng chọn để nói "đạt". Thiếu nó thì US2, US3 không có cách chứng minh.

**Independent Test**: Đo hai phim draw-real v2 và snowed-in (bản trong `films/`) cho ra đúng số đã đo ngày 2026-12-01, lệch ≤ 0,02 (draw-real: 4,41 / 1,9 % / 3,17 / 2 trên 44). Một phim AE có trung bình 2,4 bị chặn ở tầng 4 với danh sách shot yếu. Có miễn của người dùng thì qua, và việc miễn được ghi.

**Acceptance Scenarios**:

1. **Given** một bản nháp Animatic, **When** đo, **Then** thấy bốn số của phim và số của từng shot. Shot yếu được đánh dấu, kèm gợi ý theo nguyên nhân (máy đứng, ít chuyển động trong khung, shot dài). Bản nháp trượt ngưỡng thì không gửi duyệt Animatic được, trừ khi người dùng miễn.
2. **Given** phim AE đã render, **When** chạy kiểm tầng 4, **Then** phim không đạt bất kỳ ngưỡng nào bị chặn giao, và báo cáo nêu số đo, ngưỡng, các shot gây ra.
3. **Given** người dùng miễn cổng chuyển động cho một phim kèm lý do, **When** kiểm lại, **Then** kiểm đạt, lý do và người miễn được ghi trong báo cáo.
4. **Given** bước học phong cách chạy trên video mẫu, **When** xong, **Then** phong cách có bốn số chuyển động của mẫu (trung vị và khoảng) để hiện cạnh số của phim.
5. **Given** phim trang web hoặc Remotion, **When** kiểm tầng 4, **Then** bốn số vẫn được hiện để tham khảo nhưng không chặn.

---

### User Story 5 - Luật âm thanh và sổ bẫy (Priority: P3)

Kế hoạch âm thanh của phim AE thêm hai luật. Thứ nhất, tiếng minh hoạ cho một từ nằm trong khoảng lặng **4–6 khung sau từ đó**, không đè lên chữ đang đọc. Thứ hai, ở mọi từ, giọng to hơn tổng tiếng và nhạc **≥ 3 dB**. Xưởng có một **sổ bẫy** cho phim AE và Blender, gom các lỗi đã gặp. Claude đọc sổ này trước Board và trước khi làm chuyển động, và ghi thêm lỗi mới sau mỗi phim.

**Why this priority**: Hoàn thiện phương pháp, ít rủi ro, dùng lại hạ tầng Sound đã có.

**Independent Test**: Trên kế hoạch âm thanh thử có một tiếng neo vào từ: tiếng được đặt sau từ 4–6 khung. Một bản trộn cài sẵn một từ bị nhạc đè (giọng chỉ hơn 1 dB) bị báo đúng từ và đúng thời điểm. Sổ bẫy có ≥ 10 mục từ các phim đã làm, mỗi mục có cách nhận ra và cách tránh.

**Acceptance Scenarios**:

1. **Given** một tiếng neo vào từ, **When** lập kế hoạch, **Then** mốc tiếng nằm 4–6 khung sau khi từ kết thúc. Không có khoảng lặng đủ thì báo, không đặt đè lên chữ.
2. **Given** bản trộn, **When** kiểm, **Then** mọi từ có giọng hơn tiếng và nhạc ≥ 3 dB. Từ nào không đạt được liệt kê kèm thời điểm.
3. **Given** sổ bẫy, **When** bắt đầu Board, **Then** các bẫy liên quan hình được đưa vào lượt soi.

### Edge Cases

- AE chưa sẵn sàng khi dựng Board: báo mã "AE chưa sẵn sàng", không dựng bằng cách khác.
- Blender chưa cài khi phim có shot Blender: Board báo thiếu plate cho các shot đó, không thay bằng ảnh tạm.
- Shot quá ngắn (< 0,5 giây) để đo chuyển động trong shot: tính vào số của phim, không tính là shot yếu, có ghi chú.
- Cú cắt và chớp sáng tạo độ chênh rất lớn: vẫn tính như cách đo của người dùng (để khớp bảng), nhưng báo cáo hiện thêm số khi bỏ khung cắt để tham khảo.
- Trôi tay cầm cộng đường máy vượt mép nền ở zoom thấp: phương án bị đánh dấu lộ mép trước khi dựng, đề xuất giảm độ lớn hoặc dựng plate rộng hơn.
- Thời lượng shot đổi sau Voice: đường máy, rung theo tiếng, lớp trôi tự tính lại theo độ dài mới, giữ phương án.
- Phim AE cũ không có Board, phương án máy mới hay dữ liệu chuyển động: chạy như trước, chỉ cổng chuyển động hiện số tham khảo cho đến khi người dùng bật.
- Video mẫu đã xoá: bốn số chuyển động của mẫu không đo được, báo cách tải lại, cổng vẫn chạy vì ngưỡng là luật người dùng.

## Requirements *(mandatory)*

### Functional Requirements

**Board (US1)**
- **FR-001**: Phim AE có một điểm duyệt Board nằm sau Camera và trước Voice. Phim tạo mới bật mặc định; phim cũ tắt.
- **FR-002**: Xưởng PHẢI dựng được một ảnh khung chính cho mỗi shot (hoặc chỉ các shot nêu tên) từ nền, nhân vật và khung máy thật, không chuyển động, ở cỡ đủ để soi, trong ≤ 15 giây mỗi shot khi AE sẵn sàng.
- **FR-003**: Mỗi ảnh Board PHẢI có một bản chấm 11 mục (danh sách ở US1) cộng các bẫy hình của sổ bẫy, với kết quả đạt / lỗi, mức, mô tả và vị trí trên ảnh. Mức **chặn** cho 6 mục: phối cảnh; vật lơ lửng hoặc thiếu bóng tiếp xúc; tay/mặt bị che hoặc nhân vật không nổi nhất khung; liền mạch với shot kề; hai shot kề trùng cỡ cảnh và góc máy; nhân vật là của mình. Mức **nhắc** cho 5 mục: hiểu trong 1 giây, ánh sáng có nguồn, chiều sâu, đủ đồ vật, ít chữ. Vi phạm luật thế giới của FR-014 hiện ở mức nhắc, trừ vật thiếu bóng tiếp xúc (chặn).
- **FR-004**: Board PHẢI không cho gửi duyệt khi còn lỗi chặn, và PHẢI giữ lịch sử các lượt soi và sửa.
- **FR-005**: Người dùng PHẢI duyệt hoặc trả về Board, ghim ghi chú trên ảnh và gửi cho Claude; mỗi ghi chú được trả lời sau khi sửa (như Cast).
- **FR-006**: Làm giọng và Animatic PHẢI từ chối khi Board bật mà chưa duyệt.

**Máy quay (US2)**
- **FR-007**: Phương án Camera PHẢI hỗ trợ thêm: đẩy chạy ngay, theo nhân vật (đường nhiều điểm, có độ trễ), kéo để lộ; và hai lớp chồng: trôi tay cầm (độ lớn theo shot) và rung/chớp neo vào tiếng va.
- **FR-008**: Mọi chuyển động máy PHẢI tất định: dựng lại cho ra từng khung giống hệt.
- **FR-009**: Rung và chớp neo vào tiếng va PHẢI đi theo mốc tiếng khi kế hoạch âm thanh hoặc thời lượng shot đổi.
- **FR-010**: Shot Blender PHẢI giữ máy Blender đứng yên. Plate PHẢI được dựng dư mép đủ cho đường máy 2D cộng lớp trôi, và kiểm lộ mép PHẢI tính cả lớp trôi.
- **FR-011**: Mỗi phương án PHẢI ghi bằng chứng từ video mẫu cho kiểu máy, hoặc ghi nguồn khác. Lớp trôi tay cầm và kiểu đẩy chạy ngay bật mặc định cho mọi shot với độ lớn nhỏ, nguồn ghi "luật người dùng", tắt được theo shot. Máy theo nhân vật và rung theo tiếng chỉ dùng khi có bằng chứng trong mẫu hoặc khi người dùng chọn (ghi "không có trong mẫu").
- **FR-012**: Bước học máy quay PHẢI đo thêm trên shot mẫu: tốc độ lúc bắt đầu chuyển động (để biết mẫu có "chạy ngay" hay không), máy theo, và độ trôi còn lại sau khi trừ đường máy chính.
- **FR-013**: Kiểm máy quay PHẢI so bản dựng với phương án, gồm cả kiểu mới và lớp trôi.

**Thế giới và chuyển động trong khung (US3)**
- **FR-014**: Xưởng PHẢI kiểm được nền Blender theo luật thế giới: số đồ vật trong cảnh rộng (≥ 20), bóng tiếp xúc cho mọi vật đứng, nguồn sáng gắn với vật nhìn thấy, tỉ lệ shot có tiền cảnh mờ. Vi phạm hiện ở Board.
- **FR-015**: Xưởng PHẢI dựng được plate động với máy đứng yên (hạt trong vệt sáng, đèn chập chờn, thời tiết ngoài cửa sổ) cho shot Blender.
- **FR-016**: Bộ dựng AE chung PHẢI có: đổi biểu cảm qua chớp mắt (2 khung nhắm quanh mốc đổi), lấy đà – giữ – quá đà – lắng cho cử động lớn, rung tắt dần, đám đông tự thở / liếc / chớp theo hạt giống và phản ứng chung ở mốc, hạt trong vệt sáng. Tất cả tất định.
- **FR-017**: Phim đã dựng trước tính năng này PHẢI dựng lại ra kết quả như cũ khi không dùng các phần mới.

**Cổng chuyển động (US4)**
- **FR-018**: Xưởng PHẢI đo bốn số chuyển động đúng cách đo của người dùng (ảnh xám 320×180, 30 khung/giây, độ chênh độ sáng trung bình giữa hai khung liền nhau; đứng yên < 0,3; shot yếu < 1,5) cho phim và cho từng shot.
- **FR-019**: Bản nháp Animatic PHẢI hiện bốn số và đánh dấu shot yếu, kèm gợi ý theo nguyên nhân. Animatic PHẢI không gửi duyệt được khi bản nháp trượt bất kỳ ngưỡng nào của FR-020, trừ khi người dùng miễn (lý do được ghi lại).
- **FR-020**: Kiểm tầng 4 của phim AE PHẢI chặn giao khi trung bình ≤ 4, hoặc khung đứng yên > 2 %, hoặc trung vị theo shot < 3, hoặc shot yếu > 5 % số shot, hoặc độ to ngoài −14 ± 1 LUFS, hoặc đỉnh > −1 dBTP. Chỉ người dùng miễn được, việc miễn kèm lý do được ghi lại.
- **FR-021**: Bước học phong cách PHẢI đo bốn số này trên video mẫu và lưu vào phong cách để đối chiếu. Ngưỡng là luật của người dùng, không suy ra từ mẫu.
- **FR-022**: Phim trang web và Remotion PHẢI hiện bốn số để tham khảo, không chặn.

**Âm thanh và sổ bẫy (US5)**
- **FR-023**: Tiếng neo vào một từ PHẢI nằm 4–6 khung sau khi từ kết thúc. Không có khoảng lặng thì báo, không đặt đè.
- **FR-024**: Kiểm trộn PHẢI báo mọi từ mà giọng hơn tổng tiếng và nhạc < 3 dB, kèm thời điểm.
- **FR-025**: Xưởng PHẢI có sổ bẫy cho phim AE và Blender (≥ 10 mục lúc đầu, mỗi mục có cách nhận ra và cách tránh). Luồng làm phim đọc sổ trước Board và trước khi làm chuyển động, và ghi thêm sau mỗi phim.

**Chung**
- **FR-026**: Luồng làm phim AE trong skill làm phim và trong việc của app PHẢI theo thứ tự mới: Script → Cast → Camera → Board → Voice → Animatic (đo chuyển động) → Sound → render → kiểm tầng 4 (cổng chuyển động) → gói đăng.
- **FR-027**: App PHẢI hiện Board (lưới ảnh, bản chấm, ghi chú), cột chuyển động trong Animatic, và thẻ bốn số trên trang phim.
- **FR-028**: Không dùng mô hình AI tạo ảnh hay video ở bất kỳ bước nào. Không đưa âm thanh có tiếng Sonniss vào mô hình AI nào.

### Key Entities

- **Ảnh Board**: một ảnh khung chính mỗi shot, có lượt (lot), nguồn (nền, nhân vật, khung máy), thời điểm dựng.
- **Bản chấm Board**: theo shot; 11 mục cộng bẫy; mỗi mục có kết quả, mức, mô tả, vị trí; lịch sử lượt.
- **Phương án máy (mở rộng)**: kiểu chính (đẩy chạy ngay / theo / kéo / lia / đứng / đẩy có ease hai đầu), đường máy nhiều điểm, lớp trôi (độ lớn), rung theo tiếng (bật/tắt, các mốc), bằng chứng hoặc "không có trong mẫu".
- **Plate Blender (mở rộng)**: tĩnh hoặc động; độ dư mép; kết quả kiểm thế giới.
- **Số đo chuyển động**: bốn số của phim và số của từng shot, nguồn (bản nháp / bản render), ngưỡng, kết quả, miễn trừ (lý do, người miễn, thời điểm).
- **Sổ bẫy**: mục gồm tên, cách nhận ra, cách tránh, phim gặp lần đầu, nhóm (hình / chuyển động / âm thanh).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Một phim AE mới làm theo luồng mới (≥ 20 shot) đạt cả bốn ngưỡng chuyển động: trung bình > 4, khung đứng yên ≤ 2 %, trung vị theo shot ≥ 3, shot yếu ≤ 5 %. Nhịp cắt và độ dài shot nằm trong khoảng p25–p75 của video mẫu của phong cách.
- **SC-002**: Thước đo cho ra số của draw-real v2 lệch ≤ 0,02 so với bảng người dùng (4,41 / ~2 % / 3,17 / 2 trên 44).
- **SC-003**: Board bắt được ≥ 90 % lỗi cài sẵn trong bộ thử (≥ 10 lỗi thuộc 11 mục) trước khi làm chuyển động. Lỗi bị người dùng phát hiện lần đầu ở Animatic giảm ≥ 50 % so với phim AE gần nhất làm trước tính năng.
- **SC-004**: Dựng ảnh Board ≤ 15 giây mỗi shot. Dựng lại một shot sau khi sửa không dựng lại shot khác.
- **SC-005**: Dựng lại cùng phim hai lần cho ra 100 % khung trùng nhau (máy và chuyển động tất định).
- **SC-006**: 0 shot lộ mép nền trong bản render của phim thử, kể cả khi có trôi tay cầm.
- **SC-007**: Trong bản trộn của phim thử, 100 % từ có giọng hơn tiếng và nhạc ≥ 3 dB, và 100 % tiếng neo vào từ nằm 4–6 khung sau từ.
- **SC-008**: Các phim AE làm trước tính năng dựng lại cho ra kết quả trùng khung với bản cũ khi không bật phần mới.

## Assumptions

- Bốn số chuyển động dùng đúng cách đo đã khớp bảng của người dùng ngày 2026-12-01 (ảnh xám 320×180, 30 khung/giây; draw-real v2 cho ra 4,41 / 1,9 % / 3,17 / 2 trên 44).
- Ngưỡng lấy theo hai video mốc người dùng chọn (snowed-in v3, draw-real v2, 2026-12-01): shot yếu ≤ 5 % để 2/44 của draw-real v2 đạt; thêm chỉ số thứ 5 là độ to −14 ± 1 LUFS, đỉnh ≤ −1 dBTP trên bản master.
- Ngưỡng "trung vị theo shot ≥ 3" suy từ 3,17–3,37 của hai phim mục tiêu.
- Máy Blender đứng yên theo quyết định ngày 2026-11-27 (bài học charisma-30). Mọi chuyển động máy là 2D trong AE.
- Kỹ thuật (máy, chuyển động, quy trình) học từ các phim Remotion của xưởng và tài liệu skill What If. Không chép nhân vật, bối cảnh, âm thanh hay câu chuyện.
- Điểm Board dùng lại cách duyệt, ghim ghi chú và lượt của Cast (specs/034). Đo chuyển động dùng lại hạ tầng Animatic (035) và kiểm tầng (020/023). Rung theo tiếng dùng mốc của Sound (037). Máy quay mở rộng Camera (039).
- Luồng của phim trang web và Remotion không đổi, trừ việc hiện bốn số tham khảo.
- AE và Blender là phần mềm người dùng tự có. Xưởng không cài hay mua thay.
