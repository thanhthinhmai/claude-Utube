# Feature Specification: Quy trình phim Remotion đầy đủ trên app

**Feature Branch**: `076-remotion-workflow`

**Created**: 2026-12-18

**Status**: Draft

**Input**: User description: "Quy trình phim Remotion đầy đủ trên app: một phim Remotion đi hết 9 bước ngay trên app, trong chính phim đó, để người dùng tự làm được mà không cần phim nháp riêng. Các bước: Script, Voice, Design (Cast, Sets, Props), Animatic, Camera, Actions, Board theo phần, Video theo phần, Sound → Master → Publish. Mỗi bước có duyệt, ghim ghi chú kèm ảnh, Send notes to Claude; bước sau chờ bước trước. Thêm New film → Remotion. Dùng lại cái đã có. Phim cũ chạy như trước. Thử thật trên coin-flip."

## Bối cảnh

- Hôm nay một phim Remotion trên app chỉ có các điểm duyệt Script, Voice, Shots, Mix, Publish; Board (specs/073, 075) chặn video nhưng không có bước nào trước nó để duyệt nhân vật, bối cảnh, đạo cụ, nhịp cả phim, máy quay hay động tác.
- Với coin-flip (16 phút, 315 shot, 15 chương), chủ xưởng phải duyệt nhân vật và bối cảnh qua một phim nháp đứng riêng (coin-flip-sheet), động tác qua một phim nháp khác (coin-flip-acts), rồi Claude chép code qua lại. Người dùng khác không tự làm được như vậy trên app.
- Thứ tự 9 bước theo quy trình chung của phim hoạt hình 2D (chốt kịch bản, thu thoại, bảng mẫu nhân vật/đạo cụ/bối cảnh, animatic, layout và máy quay, blocking rồi polish, hậu kỳ), đã được chủ xưởng duyệt ngày 2026-12-18.

## Clarifications

### Session 2026-12-18

- Q: Giao cả 9 bước một lần hay theo đợt? → A: 2 đợt, mỗi đợt một PR. Đợt 1: cổng bước, Design (US1), Board và Video theo phần (US2), chuyển coin-flip (FR-028). Đợt 2: Animatic (US3), Camera (US4), Actions (US5), New film → Remotion (US6).
- Q: Reel camera mẫu (facebook.com/reel/2271768853722810) có phải demo "Cây tre trăm đốt" của specs/065 không? → A: Cùng demo đó; bước Camera dùng nguyên luật CC-01–CC-34 của 065, không học thêm.
- Q: Master làm bằng cách nào khi mọi phần đã có video được duyệt? → A: Ghép video các phần đã duyệt theo từng khung, rồi trộn tiếng và chuẩn âm lượng; không dựng lại hình.
- Q: Mô tả máy ở bước Camera (như video Facebook mẫu) do ai viết? → A: Claude viết kế hoạch máy bằng lời trước khi dựng (take, máy đi từ đâu tới đâu, cao/thấp, nhìn ai, cắt ẩn, cầu nối, vì sao); xưởng đo máy thật trong phim và in thành lời bên cạnh; lời và máy thật lệch nhau thì báo.
- Q: Bài học đặt máy từ các cảnh đã duyệt lưu ở đâu? → A: Chung cả xưởng, vào git: thư mục `camera-book/` ở gốc dự án (như `people/`); phim trên app duyệt xong cũng ghi vào đây. Claude đọc sổ này trước khi đặt máy cho phim sau.
- Q: Ở lần thử trên coin-flip, ai sửa theo ghi chú khi bấm "Send notes to Claude"? → A: Worker của app. coin-flip được chuyển thành việc của app (film pull/push, khi chủ xưởng duyệt) để thử đúng đường người dùng tự làm.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Duyệt Design trong chính phim (Priority: P1)

Người dùng mở một phim Remotion trên app. Sau khi lời đọc được duyệt, trang việc có bước **Design** với ba nhóm: Cast (mọi nhân vật đứng cạnh nhau đúng chiều cao, mỗi người ở góc chính diện, ¾, nghiêng và các biểu cảm phim cần), Sets (mỗi bối cảnh phim dùng một ảnh, thêm bản đêm nếu phim có cảnh đêm ở đó), Props (mỗi đạo cụ lặp lại một ảnh, ở cỡ thật cạnh tay người). Các ảnh được sinh từ chính code của phim. Người dùng ghim ghi chú (kèm ảnh nếu muốn), bấm "Send notes to Claude", Claude sửa đúng phần đó trong phim và gửi lại; người dùng duyệt từng nhóm.

**Why this priority**: nhân vật, bối cảnh và đạo cụ lặp lại trong hàng trăm shot. Duyệt chúng một lần trước mọi thứ khác là cách rẻ nhất để giữ nhất quán, và hôm nay đó chính là chỗ phải làm bằng phim nháp.

**Independent Test**: mở bước Design của một phim có 3 nhân vật, 2 bối cảnh, 2 đạo cụ: thấy đủ ảnh của cả ba nhóm, ghim một ghi chú vào bối cảnh, Claude sửa và chỉ ảnh của bối cảnh đó đổi, duyệt cả ba nhóm thì bước Design "đã duyệt".

**Acceptance Scenarios**:

1. **Given** phim có lời đọc đã duyệt, **When** người dùng mở trang việc, **Then** bước Design hiện ba nhóm Cast, Sets, Props, mỗi nhóm có ảnh sinh từ code của phim và trạng thái riêng.
2. **Given** một ghi chú trên ảnh bối cảnh bếp, **When** Claude sửa và gửi lại, **Then** chỉ ảnh bếp được vẽ lại, nhóm Cast và Props đã duyệt vẫn giữ duyệt.
3. **Given** cả ba nhóm đã duyệt, **When** người dùng xem dòng tiến trình, **Then** bước Design "đã duyệt" và bước Animatic mở.
4. **Given** sau đó Claude sửa code bối cảnh mà ảnh vẽ lại không khác, **When** trang được mở lại, **Then** nhóm Sets vẫn "đã duyệt" (như specs/075 FR-011).

---

### User Story 2 - Board và video theo phần, xem chuyển động (Priority: P1)

Sau các bước chuẩn bị, phim được chia thành phần (mặc định theo chương, 45–90 s, tối đa khoảng 30 shot). Mỗi phần đi hai vòng: **Board** (blocking: ảnh lật 5 khung kèm video nháp từng shot) rồi **Video** (polish: video hoàn chỉnh của riêng phần đó, có tiếng). Người dùng duyệt từng vòng của từng phần; video của phần giữ bản trước để so.

**Why this priority**: đây là chỗ làm ra hình và nơi lỗi chuyển động lộ ra; làm theo phần giữ mỗi lần xem ngắn và sửa rẻ. Phần lớn nền (parts, clips) đã có ở specs/075, nên giá trị lớn với công thêm ít.

**Independent Test**: phim chia 3 phần; duyệt Board phần 1, dựng video phần 1, ghi chú một shot, Claude sửa, video phần 1 mới có nút "bản trước"; phần 2 vẫn chờ Board.

**Acceptance Scenarios**:

1. **Given** phim có chương, **When** bước Board mở, **Then** các phần được đề xuất theo chương; chương dài hơn 2 phút hoặc hơn 30 shot được tách ở chỗ đổi bối cảnh.
2. **Given** Board phần P1 đã duyệt, **When** người dùng bấm dựng video P1, **Then** chỉ các shot của P1 được dựng, và video của phần hiện ra với tiếng.
3. **Given** video P1 đã có, **When** Claude sửa theo ghi chú và dựng lại, **Then** trang có cả bản mới và bản trước để so.
4. **Given** Board P2 chưa duyệt, **When** có lệnh dựng video P2, **Then** lệnh bị từ chối và nói P2 chờ Board.

---

### User Story 3 - Animatic cả phim (Priority: P2)

Sau Design, người dùng xem **Animatic**: mỗi shot một ảnh khung chính, chạy đúng nhịp lời đọc, có nhạc tạm, cả phim liền một mạch. Người dùng ghim ghi chú theo shot và giây (shot quá dài, quá ngắn, cắt sai chỗ), Claude sửa nhịp hoặc ảnh rồi gửi lại.

**Why this priority**: bắt lỗi nhịp và thời lượng trước khi tốn công làm chuyển động; rẻ vì chỉ cần một ảnh mỗi shot.

**Independent Test**: một phim 3 phút: animatic dài đúng bằng lời đọc, mỗi shot đổi ảnh đúng mốc của nó, ghi chú ở giây 42 được gắn vào đúng shot.

**Acceptance Scenarios**:

1. **Given** Design đã duyệt, **When** bước Animatic mở, **Then** có một video cả phim, mỗi shot một ảnh khung chính, tiếng là lời đọc đã duyệt và nhạc tạm.
2. **Given** người dùng ghim ghi chú khi video đang ở giây 42, **When** ghi chú được lưu, **Then** nó gắn vào shot đang chiếu ở giây đó.
3. **Given** Claude đổi độ dài một shot, **When** animatic được dựng lại, **Then** tổng độ dài vẫn bằng lời đọc và các luật nhịp hiện có vẫn được kiểm.

---

### User Story 4 - Camera theo cảnh (Priority: P2)

Sau Animatic, người dùng duyệt **Camera** theo cảnh. Mỗi cảnh mở đầu bằng **mô tả máy** như video mẫu: Claude viết kế hoạch bằng lời (take nào, máy bắt đầu ở đâu, đi đường nào, cao hay thấp, đẩy hay lùi, nhìn vào ai, cắt ẩn và cầu nối ở đâu, và vì sao đặt như vậy); ngay cạnh là mô tả xưởng đo từ máy thật (đi bao nhiêu mét, hạ bao nhiêu, zoom bao nhiêu phần trăm, nhìn vào ai) và chỗ hai bên lệch nhau. Với phim dùng máy 3D: mỗi cảnh một đường máy liền mạch (shot là các đoạn liên tiếp, cắt ẩn sau tiền cảnh, nối bằng cầu), xem bảng 4 ô dạng video (sơ đồ từ trên có vệt đường máy, bố cục 3D, khung phim, đường cao độ) và kết quả kiểm máy. Với phim máy 2D: mỗi shot một dòng (đẩy, kéo, trôi, độ zoom) kèm ảnh đầu và cuối. Người dùng ghim ghi chú, Claude sửa, duyệt từng cảnh. Mỗi cảnh được duyệt thành một trang của **sổ máy quay** chung của xưởng (loại cảnh → cách đặt máy → vì sao, kèm số đo và ảnh); trước khi đặt máy cho phim sau, Claude đọc sổ này và ghi trong kế hoạch trang nào nó dựa vào.

**Why this priority**: máy quay quyết định cảm giác chuyển động của cả phim; chủ xưởng đã yêu cầu bước này (specs/065) nhưng nó chưa có chỗ trên app. Mục tiêu lâu dài: xưởng học được cách đặt máy từ chính những cảnh chủ xưởng đã duyệt.

**Independent Test**: một cảnh 6 shot dùng máy 3D: bảng 4 ô chạy hết cảnh, camcheck 0 lỗi, một ghi chú trên sơ đồ được Claude sửa và chỉ cảnh đó dựng lại.

**Acceptance Scenarios**:

1. **Given** phim dùng máy 3D, **When** bước Camera mở, **Then** mỗi cảnh có video bảng 4 ô và danh sách lỗi kiểm máy.
2. **Given** phim không dùng máy 3D, **When** bước Camera mở, **Then** mỗi shot có cách đi máy và ảnh đầu/cuối.
3. **Given** một cảnh có lỗi kiểm máy chặn, **When** người dùng bấm duyệt cảnh đó, **Then** nút bị khoá và nêu lỗi.
4. **Given** một cảnh có kế hoạch máy bằng lời, **When** bước Camera mở, **Then** cảnh đó hiện lời của Claude, lời xưởng đo từ máy thật, và mọi chỗ lệch (vd. lời nói "đẩy vào" mà máy thật lùi ra).
5. **Given** chủ xưởng duyệt một cảnh, **When** duyệt xong, **Then** sổ máy quay có thêm một trang cho cảnh đó; phim sau đặt máy cho một cảnh cùng loại thì kế hoạch nêu trang đã dựa vào.

---

### User Story 5 - Actions: động tác lặp lại (Priority: P2)

Bước **Actions** liệt kê các động tác lặp lại của phim (tung xu, rửa bát, ngồi, nằm, đi, cầm đồ…), mỗi động tác một shot mẫu lấy từ chính phim kèm ảnh lật và video, và các shot khác dùng cùng động tác. Duyệt một động tác là duyệt cách làm dùng chung cho mọi shot có nó.

**Why this priority**: lỗi động tác (xu tự bay, không ai rửa bát, ngồi lệch giường) lặp lại khắp phim; sửa ở một chỗ dùng chung rẻ hơn sửa từng shot.

**Independent Test**: phim có động tác "tung xu" ở 35 shot: bước Actions hiện một mục "tung xu" với shot mẫu, video và danh sách 35 shot; sửa và duyệt xong thì các shot đó dùng bản đã duyệt.

**Acceptance Scenarios**:

1. **Given** phim có động tác dùng ở nhiều shot, **When** bước Actions mở, **Then** mỗi động tác có shot mẫu, ảnh lật, video và số shot dùng nó.
2. **Given** một động tác đã duyệt, **When** Claude đổi cách làm động tác đó, **Then** động tác về "phải duyệt lại" trừ khi hình vẽ lại không đổi.

---

### User Story 6 - Mở phim Remotion từ app và đi hết quy trình (Priority: P3)

Người dùng bấm **New film → Remotion** trên app, chọn template (hoặc phim trống), nhập đề và độ dài; phim mới có đủ 9 bước bật sẵn. Người dùng đi từ Script đến Publish mà không cần mở chat.

**Why this priority**: là mục tiêu cuối (người dùng tự làm), nhưng dựa trên mọi bước ở trên.

**Independent Test**: tạo phim 1 phút từ app, đi qua 9 bước chỉ bằng các nút và ghi chú trên app, có master và gói đăng ở cuối.

**Acceptance Scenarios**:

1. **Given** app đang chạy, **When** người dùng chọn New film → Remotion và điền đề, **Then** một việc mới mở với 9 bước, bước đầu là Script.
2. **Given** việc đang ở một bước chờ duyệt, **When** người dùng bấm "Send notes to Claude", **Then** Claude sửa trong việc của app (không cần phiên chat) và gửi lại bước đó.

---

### Edge Cases

- Phim cũ (không bật quy trình mới) mở trên app: chỉ có các bước như hôm nay, không có bước mới nào chặn render.
- Phim không có chương: phần mặc định chia theo bối cảnh liên tiếp, mỗi phần 45–90 s.
- Một nhân vật hay bối cảnh mới xuất hiện sau khi Design đã duyệt (kịch bản đổi): nhóm đó về "phải duyệt lại" chỉ với mục mới; mục cũ giữ duyệt.
- Kịch bản hay lời đọc đổi sau Animatic: Animatic và các bước sau nó về "phải duyệt lại" theo phần bị ảnh hưởng, không phải cả phim.
- Một sửa ở Design chạm tới shot đã có video phần: phần đó về "phải duyệt lại" chỉ khi hình của nó đổi.
- Dựng trên GPU rơi về phần mềm: bước dừng và báo, không tự dựng bằng phần mềm.
- Người dùng bấm duyệt trong khi Claude đang sửa bước đó: duyệt bị từ chối cho tới khi lượt sửa xong.
- Bước Camera với phim chưa có máy 3D: không chặn, dùng nhánh máy 2D.
- Ghi chú dán ảnh lớn hơn giới hạn: từ chối kèm thông báo (như specs/075 FR-010).

## Requirements *(mandatory)*

### Functional Requirements

**Quy trình và cổng**

- **FR-001**: Một phim Remotion bật quy trình mới PHẢI có đúng 9 bước theo thứ tự: Script, Voice, Design, Animatic, Camera, Actions, Board theo phần, Video theo phần, Sound → Master → Publish.
- **FR-002**: Mỗi bước PHẢI có trạng thái (chưa tới, sẵn sàng, chờ duyệt, đã duyệt, phải duyệt lại) và chỉ mở khi bước trước nó đã duyệt; Board và Video mở theo từng phần (phần P2 không chờ video P1).
- **FR-003**: Mọi bước có hình (Design, Animatic, Camera, Actions, Board, Video) PHẢI cho ghim ghi chú lên hình (kèm tối đa 4 ảnh như specs/075 FR-010) và "Send notes to Claude".
- **FR-004**: "Send notes to Claude" PHẢI tạo một lượt sửa do worker của app chạy (không cần phiên chat), chỉ chạm các mục có ghi chú, trả lời từng ghi chú (đã sửa, hoặc lý do chưa sửa) rồi gửi lại bước đó.
- **FR-005**: Chỉ người dùng (không phải Claude) được duyệt một bước, một nhóm, một phần hay một động tác. Claude không được tự miễn hay tự duyệt.
- **FR-006**: Một mục đã duyệt PHẢI giữ duyệt khi code đổi mà hình vẽ lại không đổi (mở rộng specs/075 FR-011 cho mọi bước có hình), và về "phải duyệt lại" khi hình đổi.
- **FR-007**: Phim không bật quy trình mới PHẢI chạy y như hôm nay (các bước, cổng và dấu không đổi).

**Design**

- **FR-008**: Bước Design PHẢI có ba nhóm duyệt riêng: Cast, Sets, Props.
- **FR-009**: Cast PHẢI tự sinh từ danh sách nhân vật của phim: một ảnh xếp hàng mọi nhân vật đúng chiều cao; mỗi nhân vật một ảnh có góc chính diện, ¾, nghiêng; và các biểu cảm mà kịch bản dùng.
- **FR-010**: Sets PHẢI tự sinh mỗi bối cảnh phim dùng một ảnh, thêm bản đêm hay tối khi phim có cảnh đó ở bối cảnh ấy, kèm số shot dùng nó.
- **FR-011**: Props PHẢI tự sinh mỗi đạo cụ dùng ở từ 2 shot trở lên một ảnh, cạnh một bàn tay ở cùng tỉ lệ, kèm số shot dùng nó.
- **FR-012**: Ảnh Design PHẢI vẽ bằng chính code phim dùng (không có bản sao riêng), nên sửa một mục là sửa cho mọi shot dùng nó.

**Animatic**

- **FR-013**: Animatic PHẢI là một video cả phim: mỗi shot một ảnh khung chính trong đúng khoảng thời gian của shot, tiếng là lời đọc đã duyệt cộng nhạc tạm.
- **FR-014**: Ghi chú trên Animatic PHẢI gắn vào shot đang chiếu ở giây được ghim.
- **FR-015**: Đổi độ dài shot ở Animatic PHẢI giữ tổng độ dài bằng lời đọc và chạy lại các luật nhịp hiện có (qc plan) trước khi gửi lại.

**Camera**

- **FR-016**: Phim dùng máy 3D PHẢI có ở bước Camera, cho mỗi cảnh: video bảng 4 ô (specs/065) và kết quả kiểm máy; lỗi chặn khoá nút duyệt cảnh đó.
- **FR-017**: Phim máy 2D PHẢI có ở bước Camera, cho mỗi shot: cách đi máy (đẩy, kéo, trôi, zoom) và ảnh khung đầu, khung cuối.
- **FR-018**: Camera PHẢI duyệt theo cảnh; sửa một cảnh chỉ làm cảnh đó "phải duyệt lại".
- **FR-018a**: Mỗi cảnh PHẢI có kế hoạch máy bằng lời do Claude viết trước khi dựng (take, điểm đầu, đường đi, độ cao, đẩy/lùi, nhìn vào ai, cắt ẩn, cầu nối, vì sao). Thiếu kế hoạch thì cảnh không gửi duyệt được.
- **FR-018b**: Xưởng PHẢI đo máy thật của mỗi cảnh (3D: đường máy theo mét, độ cao, góc, người trong khung; 2D: đẩy/kéo, zoom %, trôi) và in thành lời cạnh kế hoạch; chỗ lời và máy thật lệch nhau (chiều đi, đẩy/lùi, cao/thấp, nhìn vào ai, số take, cắt ẩn) PHẢI hiện rõ và khoá nút duyệt cảnh đó cho tới khi Claude sửa máy hoặc sửa lời.
- **FR-018c**: Duyệt một cảnh PHẢI ghi một trang vào sổ máy quay chung của xưởng (`camera-book/`, vào git): loại cảnh, kế hoạch, vì sao, số đo, ảnh nhỏ, phim và cảnh gốc. Duyệt lại cùng cảnh thì thay trang cũ, không thêm trang trùng.
- **FR-018d**: Trước khi viết kế hoạch máy, Claude PHẢI đọc sổ máy quay và ghi trong kế hoạch các trang đã dựa vào (hoặc "không có trang nào hợp").

**Actions**

- **FR-019**: Bước Actions PHẢI liệt kê các động tác dùng ở từ 2 shot trở lên, mỗi động tác có một shot mẫu từ chính phim, ảnh lật, video và danh sách shot dùng nó.
- **FR-020**: Danh sách động tác PHẢI lấy từ khai báo trong phim (động tác nào, shot nào); Claude đề xuất danh sách, người dùng thêm hay bớt được bằng ghi chú.
- **FR-021**: Duyệt một động tác là duyệt cách làm dùng chung; Board của một phần nêu rõ shot nào dùng động tác chưa duyệt.

**Board và Video theo phần**

- **FR-022**: Phần mặc định PHẢI theo chương; chương dài hơn 2 phút hoặc hơn 30 shot tách ở chỗ đổi bối cảnh; phim không có chương chia theo bối cảnh liên tiếp, mỗi phần 45–90 s.
- **FR-023**: Board theo phần dùng Board của specs/073–075 (ảnh lật, 15 mục, video từng shot).
- **FR-024**: Video theo phần PHẢI dựng chỉ các shot của phần (trên GPU), hiện video của phần có tiếng trên app, giữ một bản trước để so, và nhận ghi chú theo giây.
- **FR-025**: Dựng video một phần PHẢI chờ Board của phần đó đã duyệt.

**Sound, Master, Publish**

- **FR-026**: Bước cuối dùng lại Mix, master và gói đăng hiện có; chỉ mở khi mọi phần đã có video được duyệt. Master PHẢI ghép từ video các phần đã duyệt theo từng khung (không dựng lại hình), rồi trộn tiếng và chuẩn âm lượng; phần nào có code đổi sau khi video được duyệt thì master từ chối và nêu phần đó.

**Mở phim và chuyển phim cũ**

- **FR-027**: App PHẢI có New film → Remotion (chọn template hay phim trống, đề, độ dài, ngôn ngữ); phim mới bật sẵn 9 bước.
- **FR-028**: PHẢI bật được quy trình mới cho một phim Remotion đang có, kèm chuyển các lần duyệt đã có (Script, Voice; Characters, Sets từ phim nháp coin-flip-sheet) vào bước tương ứng khi hình khớp.
- **FR-030**: PHẢI chuyển được một việc mở từ chat thành việc của app (giữ phim, các lần duyệt và ghi chú), để từ đó "Send notes to Claude" do worker của app chạy; chỉ chạy khi chủ xưởng đồng ý, và đi qua film pull rồi film push.
- **FR-029**: Tiền tốn thêm (giọng, nhạc, tiếng ElevenLabs) vẫn chỉ chạy khi người dùng đồng ý như hôm nay; các bước mới không tự tiêu credit.

### Key Entities

- **Workflow của phim**: phim có bật quy trình mới hay không, và trạng thái của từng bước.
- **Mục duyệt**: một thứ người dùng duyệt (nhóm Design, một bối cảnh, một cảnh máy, một động tác, một phần); có hình, dấu hình lúc duyệt, ghi chú, lượt gửi.
- **Nhóm Design**: Cast, Sets, Props; mỗi nhóm gồm các mục (một nhân vật, một bối cảnh, một đạo cụ) với số shot dùng.
- **Cảnh máy**: một dải shot liền nhau dùng một đường máy (3D) hay danh sách cách đi máy (2D); có kế hoạch bằng lời của Claude, mô tả đo được và danh sách lệch.
- **Trang sổ máy quay**: loại cảnh (vd. "bữa ăn trong bếp, 3 người, 1 người nói"), kế hoạch, vì sao, số đo, ảnh nhỏ, phim và cảnh gốc, ngày duyệt.
- **Động tác**: tên, shot mẫu, các shot dùng, trạng thái.
- **Phần**: dải shot liền nhau; có Board và Video, mỗi thứ một trạng thái; video có bản trước.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Một người dùng không mở chat có thể đưa một phim 1 phút từ New film tới master và gói đăng chỉ bằng app.
- **SC-002**: Với coin-flip, các lần duyệt Characters và Sets đã có được chuyển vào bước Design mà người dùng không phải duyệt lại mục nào có hình không đổi.
- **SC-003**: Không còn cần phim nháp riêng: duyệt Design, Actions cho coin-flip diễn ra trong chính coin-flip (0 tệp chép qua lại giữa các phim).
- **SC-004**: Một ghi chú trên một mục chỉ làm vẽ lại mục đó và các shot dùng nó; các mục khác đã duyệt giữ nguyên trạng thái (đo trên coin-flip: sửa một bối cảnh không đổi trạng thái của Cast, Props, các bối cảnh khác).
- **SC-009**: Mỗi cảnh ở bước Camera có kế hoạch bằng lời và mô tả đo được; một lệch cố ý giữa lời và máy (thử trên một cảnh) luôn được báo. Sau khi duyệt N cảnh, sổ máy quay có đúng N trang.
- **SC-005**: Animatic cả phim coin-flip (16 phút) có trên app trong vòng 15 phút kể từ khi Design được duyệt.
- **SC-006**: Mỗi phần của coin-flip được xem trọn (Board hoặc Video) trong 15 phút hay ít hơn.
- **SC-008**: Từ lúc phần cuối cùng của coin-flip được duyệt video tới khi có master: dưới 30 phút (không dựng lại hình).
- **SC-007**: Phim Remotion cũ (không bật quy trình mới) cho đúng các bước, cổng và dấu như trước (mọi test hiện có đạt).

## Assumptions

- Chỉ áp cho phim Remotion; phim After Effects và trang web giữ quy trình hiện có. Bước Cast của phim AE không đổi; Design của Remotion có thể dùng lại khung ghim/ghi chú của nó.
- Người duyệt là người dùng của việc trên app (chủ xưởng hay người được giao), như các điểm duyệt hiện có.
- Ảnh và video đều do code của xưởng vẽ trên GPU (hiến pháp VII); không có mô hình AI sinh hình.
- Nhạc tạm của Animatic lấy từ kho nhạc đã có của phim hay thư viện, không sinh mới.
- Luật máy quay 3D là luật của specs/065 (34 luật CC-01–CC-34 từ demo "Cây tre trăm đốt"; reel chủ xưởng gửi là cùng demo đó).
- Phần theo chương dùng `episode.json → board.parts` của specs/075; Video theo phần dùng `remotion fix` hiện có (khoảng 10 phút cố định mỗi lần).
- Giao 2 đợt: đợt 1 gồm FR-001–FR-012, FR-022–FR-026, FR-028–FR-030; khi chỉ đợt 1 có, các bước Animatic, Camera, Actions hiện "sắp có" và không chặn Board. Đợt 2 bật chúng.
- coin-flip là phim thử; hai phim nháp coin-flip-sheet và coin-flip-acts sẽ không còn cần sau khi chuyển xong.
