# Feature Specification: Chọn góc máy theo ngữ pháp cắt của video mẫu

**Feature Branch**: `043-shot-angles`
**Created**: 2026-11-30
**Status**: Draft
**Input**: "Chọn góc máy theo ngữ pháp cắt của video mẫu cho phim After Effects/Blender. Hiện cỡ cảnh và góc từng shot do Claude tự viết, chỉ bị ràng theo tỉ lệ tổng; specs/039 chỉ lo zoom/trôi trong một shot. Video mẫu có luật đo được (camera-042.md): 64 % chỗ cắt đổi cỡ cảnh, chủ yếu 1 bậc, vào/ra cân bằng; cùng cỡ cùng bối cảnh thì mỗi lần cắt đổi góc (ngược, ngang, sau lưng); dirty single/two-shot với đầu mờ tiền cảnh trong hội thoại; 91 % ngang mắt, góc cao gần như chỉ ở cảnh rất rộng; shot cuối dài, kéo ra. Cần: (1) sơ đồ nhìn từ trên của mỗi bối cảnh (chỗ đứng nhân vật, đường 180°, các hướng máy đặt được); (2) gợi ý cỡ cảnh + góc + hướng máy cho từng shot theo chuỗi, có bằng chứng shot mẫu, ghi vào kế hoạch shot; (3) kiểm từng chỗ cắt: vượt đường 180°, cùng cỡ cùng bối cảnh mà không đổi góc (luật 30°), hướng nhìn/hướng đi không khớp, phân bố bước đổi cỡ lệch video mẫu; miễn theo shot chỉ người dùng; (4) ảnh điểm duyệt Camera xem theo chuỗi như storyboard."

## Bối cảnh

Người dùng thấy phần góc máy của phim "rất kém" (2026-11-30). Hai nguyên nhân:

1. **Lỗi dữ liệu** (đã sửa ở mức Trực tiếp, commit c1944c1): thư viện máy quay của phong cách bright-suburb có cỡ cảnh trống ở cả 2.911 shot mẫu, nên gợi ý máy quay của specs/039 không khớp được theo cỡ cảnh.
2. **Lỗ hổng** (tính năng này): specs/039 chỉ chọn **chuyển động máy bên trong một shot** (zoom, trôi, ease). Còn **chọn góc máy giữa các shot** (cỡ cảnh nào, nhìn từ hướng nào, cắt sang đâu) vẫn do Claude tự viết, chỉ bị ràng bởi tỉ lệ tổng của cả phim. Không có gì kiểm luật liền mạch của dựng phim (đường 180°, luật 30°, hướng nhìn), dù video mẫu tuân theo chúng rất đều và đã đo được (`references/whatif-long/analysis/camera-042.md`, 12 video, 2.911 shot).

Phim AE dựng mỗi shot bằng một **ảnh nền phối cảnh** (plate) vẽ từ bối cảnh 3D với một vị trí máy và một điểm nhìn, nhân vật 2D đặt lên trên. Vì bối cảnh có toạ độ, hướng máy và chỗ đứng của nhân vật đều đo được, nên các luật trên kiểm được bằng số.

## Clarifications

### Session 2026-11-30

- Q: Lỗi nào chặn bước dựng bản cuối? → A: Luật liền mạch chặn (vượt đường 180°, cắt giật dưới 30°, hướng nhìn/hướng đi đảo bên); lệch ngữ pháp so với video mẫu chỉ báo.
- Q: Hướng máy khuyên dùng chưa có ảnh nền, bối cảnh vẽ được, có tự vẽ ảnh nền mới không? → A: Ở giai đoạn thử, Claude tự vẽ; ở phim thật, chỉ vẽ khi người dùng chọn phương án đó.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Sơ đồ bối cảnh nhìn từ trên (Priority: P1)

Với mỗi bối cảnh dùng trong một phim AE, xưởng có một **sơ đồ nhìn từ trên**: mặt sàn của bối cảnh, chỗ đứng và hướng mặt của từng nhân vật trong từng cảnh (đoạn phim liền nhau ở cùng bối cảnh), **đường hành động** (đường 180°) nối hai nhân vật chính của cảnh, và mọi **hướng máy** đặt được (mỗi ảnh nền đã có, hoặc vẽ được, là một hướng: vị trí máy, điểm nhìn, ống kính). Mỗi shot của phim ghi nó thuộc cảnh nào và dùng hướng máy nào. Sơ đồ xuất được thành một ảnh để người dùng và Claude cùng nhìn.

**Why this priority**: Không có sơ đồ thì không kiểm được đường 180° hay luật 30°, cũng không gợi ý được hướng máy. Sơ đồ tự có giá trị: Claude đọc nó khi tự lập bảng shot, và người dùng nhìn một ảnh là biết máy đặt ở đâu.

**Independent Test**: Trên phim demo của tính năng (một bối cảnh, hai nhân vật, ≥ 8 shot): sơ đồ có đủ chỗ đứng của 2 nhân vật, đường 180° đúng đoạn nối hai người, và mọi hướng máy của các shot; ảnh sơ đồ vẽ đủ các thứ đó; mỗi shot chỉ ra được hướng máy và phía của đường 180° mà máy đứng.

**Acceptance Scenarios**:

1. **Given** một phim AE có bối cảnh và các ảnh nền của nó, **When** lập sơ đồ, **Then** mỗi ảnh nền thành một hướng máy trên sơ đồ (vị trí, hướng nhìn, góc nhìn), và mỗi hướng biết cao độ máy (ngang mắt, cao, từ trên xuống, thấp).
2. **Given** một cảnh có hai nhân vật, **When** ghi chỗ đứng, **Then** sơ đồ vẽ đường 180° qua hai người và tô hai nửa sàn; mỗi hướng máy được gắn một phía (A, B, hoặc nằm trên đường).
3. **Given** một cảnh chỉ có một nhân vật, **When** lập sơ đồ, **Then** đường hành động lấy theo hướng nhìn hoặc hướng đi của nhân vật đó; cảnh không có nhân vật thì không có đường và không bị kiểm 180°.
4. **Given** nhân vật đổi chỗ giữa cảnh (đi sang chỗ khác), **When** ghi chỗ đứng theo shot, **Then** đường 180° được tính lại từ shot đó; shot có cú di chuyển của nhân vật hoặc máy làm đổi đường được đánh dấu "đường đổi hợp lệ".

---

### User Story 2 - Kiểm từng chỗ cắt theo luật liền mạch (Priority: P1)

Sau khi có bảng shot (trước khi dựng, và lại sau bản nháp), xưởng kiểm **mỗi chỗ cắt** giữa hai shot liền nhau và cả chuỗi shot của phim:

- **Vượt đường 180°**: hai shot liền nhau trong cùng cảnh đặt máy ở hai phía khác nhau của đường hành động, mà không có shot đứng trên đường hay cú di chuyển làm đổi đường.
- **Cắt giật (luật 30°)**: hai shot liền nhau cùng chủ thể, cùng cỡ cảnh, mà hướng máy lệch nhau dưới 30°.
- **Hướng nhìn và hướng đi**: nhân vật nhìn hay đi về bên trái màn hình ở shot trước phải giữ bên trái ở shot sau (cùng cảnh, cùng phía đường); shot cắt sang thứ nhân vật đang nhìn phải đặt thứ đó ở phía ngược lại của khung.
- **Ngữ pháp của phong cách**: phân bố bước đổi cỡ cảnh ở chỗ cắt (giữ cỡ, 1 bậc, 2 bậc, ≥ 3 bậc), tỉ lệ cắt vào/ra, chuỗi cùng cỡ dài nhất, tỉ lệ góc máy (ngang mắt, qua vai, cao, từ trên, thấp), shot cuối của phim, so với video mẫu của phong cách.

Mỗi lỗi ghi mã hai shot, mốc giây, luật bị vi phạm, số đo và cách sửa. Người dùng miễn được từng shot cho từng luật kèm lý do; Claude không tự miễn.

**Why this priority**: Kiểm được là chặn được phim kém trước khi tốn thời gian dựng, kể cả khi bảng shot do Claude tự viết. Chạy được trên phim cũ có sơ đồ.

**Independent Test**: Một phim thử dựng sẵn với đúng 1 chỗ vượt 180°, 1 chỗ cắt giật, 1 chỗ hướng nhìn ngược và chuỗi 6 shot cùng cỡ: bước kiểm báo đủ 4 lỗi, đúng mã shot; sửa từng chỗ rồi chạy lại thì hết lỗi đó. Phim demo sau khi làm theo gợi ý (US3) không còn lỗi chặn nào.

**Acceptance Scenarios**:

1. **Given** shot S3 và S4 cùng cảnh, máy ở phía A rồi phía B, **When** kiểm, **Then** báo "vượt đường 180° tại S3→S4" kèm mốc giây và hai cách sửa (đổi hướng máy của S4 sang phía A, hoặc chèn một shot trên đường).
2. **Given** S5 và S6 cùng chủ thể, cùng cỡ med, hướng máy lệch 12°, **When** kiểm, **Then** báo "cắt giật S5→S6: lệch 12° < 30°, cùng cỡ" và gợi ý đổi cỡ một bậc hoặc đổi hướng máy.
3. **Given** một chuỗi 6 shot cùng cỡ trong khi chuỗi dài nhất của video mẫu ở bách phân vị 95 là 3, **When** kiểm, **Then** báo lệch ngữ pháp kèm số của video mẫu.
4. **Given** người dùng miễn S4 cho luật vượt 180° với lý do "cố ý gây mất phương hướng", **When** kiểm lại, **Then** lỗi đó thành "đã miễn" kèm lý do; trong việc của app, lệnh miễn bị từ chối.
5. **Given** phim không có sơ đồ bối cảnh, **When** kiểm, **Then** chỉ chạy phần ngữ pháp của phong cách, và báo rõ phần 180°, 30°, hướng nhìn chưa kiểm vì thiếu sơ đồ.

---

### User Story 3 - Gợi ý cỡ cảnh, góc và hướng máy theo chuỗi (Priority: P1)

Khi lập bảng shot của phim AE (mỗi shot có lời, nhân vật, hành động, bối cảnh, thời lượng dự kiến), xưởng gợi ý **cho cả chuỗi shot** của mỗi cảnh: cỡ cảnh, cao độ máy, kiểu khung (một người, hai người, qua vai, có đầu mờ ở tiền cảnh, nhóm, không người) và **hướng máy** trên sơ đồ, sao cho chuỗi vừa qua được mọi luật của US2 vừa khớp ngữ pháp của video mẫu. Mỗi shot có 2–3 phương án; phương án đầu là khuyên dùng; mỗi phương án có **bằng chứng**: một chuỗi shot mẫu giống nhất (cùng kiểu cảnh: hội thoại, một người hành động, tiết lộ, mở cảnh), khung của shot mẫu đó, và một dòng lý do. Phương án được chọn ghi vào kế hoạch shot của phim, và gợi ý chuyển động máy của specs/039 chạy tiếp trên cỡ cảnh đã chọn. Hướng máy chưa có ảnh nền thì phương án ghi rõ "cần vẽ ảnh nền mới" kèm vị trí máy và điểm nhìn đề xuất.

**Why this priority**: Đây là phần sửa tận gốc chuyện góc máy kém: Claude không còn chọn góc theo cảm nhận. Chạy được không cần điểm duyệt: ở giai đoạn thử, Claude lấy phương án khuyên dùng.

**Independent Test**: Bảng shot của phim demo (≥ 8 shot, có một đoạn hội thoại hai người và một đoạn một người hành động): mỗi shot có 2–3 phương án có bằng chứng; chuỗi phương án khuyên dùng qua mọi luật chặn của US2; trong đoạn hội thoại có ít nhất một shot qua vai hoặc có đầu mờ tiền cảnh; phân bố bước đổi cỡ của chuỗi khuyên dùng nằm trong khoảng của video mẫu (SC-003).

**Acceptance Scenarios**:

1. **Given** một cảnh hội thoại hai người ở cùng bối cảnh, 6 shot, **When** gợi ý, **Then** chuỗi khuyên dùng mở bằng một shot rộng hoặc hai người, rồi xen shot từng người hoặc qua vai ở **cùng một phía** đường 180°, mỗi lần cắt đổi cỡ hoặc đổi hướng ≥ 30°.
2. **Given** shot cuối của phim, **When** gợi ý, **Then** phương án khuyên dùng theo shot cuối của video mẫu (dài hơn trung vị, kéo ra) và ghi bằng chứng.
3. **Given** một shot cần hướng máy mà bối cảnh chưa có ảnh nền, **When** gợi ý, **Then** phương án ghi "cần ảnh nền mới" kèm vị trí và điểm nhìn đề xuất; bối cảnh vẽ được thì ảnh nền được vẽ theo FR-011, không vẽ được thì phương án không bị chọn tự động.
4. **Given** người dùng đã chọn phương án cho S3 và S5, **When** gợi ý lại cho các shot khác, **Then** S3 và S5 được giữ, các shot còn lại được chọn sao cho chuỗi vẫn qua luật quanh S3 và S5.
5. **Given** phong cách không có nhãn góc máy cho shot mẫu, **When** gợi ý, **Then** lệnh dừng, báo cần học lại nhãn (và lệnh cần chạy), không gợi ý theo cảm nhận.

---

### User Story 4 - Storyboard ở điểm duyệt Camera (Priority: P2)

Ở điểm duyệt Camera của phim AE (specs/039), người dùng xem các shot **theo chuỗi như storyboard**: ảnh thử của phương án đang chọn xếp theo thứ tự phim, mỗi cảnh một hàng, kèm sơ đồ nhìn từ trên của cảnh (hướng máy của từng shot đánh số trên sơ đồ), cỡ cảnh và góc dưới mỗi ảnh, và dấu lỗi của US2 ngay tại chỗ cắt. Đổi phương án của một shot thì storyboard và dấu lỗi cập nhật. Người dùng vẫn ghim ghi chú và "Send notes to Claude" như specs/039.

**Why this priority**: Góc máy chỉ đánh giá được khi nhìn cả chuỗi; trang hiện tại xem từng shot riêng. Phim vẫn làm được với US1–US3 (Claude chọn và kiểm).

**Independent Test**: Mở điểm duyệt Camera của phim demo: thấy mọi shot theo thứ tự, mỗi cảnh một hàng, có sơ đồ cảnh với hướng máy đánh số khớp shot; đổi phương án một shot tạo một lỗi vượt 180° thì dấu lỗi hiện ở đúng chỗ cắt trong ≤ 2 giây.

**Acceptance Scenarios**:

1. **Given** phim có 3 cảnh, **When** mở storyboard, **Then** thấy 3 hàng, mỗi hàng có sơ đồ cảnh và các ảnh thử theo thứ tự.
2. **Given** người dùng đổi phương án của S4 sang hướng máy ở phía bên kia đường, **When** đổi, **Then** chỗ cắt S3→S4 và S4→S5 hiện dấu lỗi kèm lời giải thích.
3. **Given** chế độ không có giao diện, **When** tới điểm duyệt Camera, **Then** Claude gửi ảnh storyboard (một ảnh mỗi cảnh) trong chat.

---

### Edge Cases

- Cảnh có ba người trở lên: đường hành động theo hai người đang nói chuyện với nhau ở shot đó; shot nhóm không có cặp chính thì chỉ kiểm luật 30° và hướng đi.
- Shot thẻ chữ, đồ hoạ toàn khung, hay cận đồ vật không có nhân vật: không kiểm 180° và hướng nhìn, vẫn tính vào ngữ pháp cỡ cảnh như video mẫu (cỡ `insert`).
- Chỗ cắt sang bối cảnh khác: không kiểm 180° và 30°, vẫn tính bước đổi cỡ.
- Hai shot liền nhau dùng cùng một ảnh nền nhưng zoom khác cỡ (một bậc trở lên): không phải cắt giật.
- Shot có máy hoặc nhân vật di chuyển qua đường 180° ngay trong shot: shot sau được phép ở phía mới.
- Nhãn góc máy của video mẫu có shot hai lượt gán nhãn không thống nhất: các shot đó không vào số đo ngữ pháp và không làm bằng chứng.
- Phim cũ đã dựng mà chưa có sơ đồ: bước kiểm chỉ chạy phần ngữ pháp (US2 kịch bản 5); không bắt phim cũ làm lại.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Mỗi bối cảnh của phim AE PHẢI có được một sơ đồ nhìn từ trên gồm: mặt sàn, mọi hướng máy (vị trí, hướng nhìn, góc nhìn, cao độ máy) lấy từ các ảnh nền của bối cảnh, và chỗ đứng cùng hướng mặt của nhân vật theo từng shot.
- **FR-002**: Mỗi shot của phim AE PHẢI ghi cảnh nó thuộc về, hướng máy nó dùng và nhân vật nào trong khung; thiếu thì bước kiểm báo đúng shot thiếu.
- **FR-003**: Hệ thống PHẢI tính đường hành động của mỗi cảnh (theo FR-001, edge cases) và phía của mỗi hướng máy so với đường đó.
- **FR-004**: Hệ thống PHẢI xuất sơ đồ thành ảnh: mặt sàn, nhân vật, đường 180°, hai nửa sàn, hướng máy đánh số theo shot.
- **FR-005**: Bước kiểm PHẢI báo mọi chỗ cắt vượt đường 180° không hợp lệ, cắt giật dưới 30° cùng cỡ cùng chủ thể, và hướng nhìn/hướng đi đảo bên, mỗi lỗi kèm mã shot, mốc giây, số đo và cách sửa.
- **FR-006**: Bước kiểm PHẢI so ngữ pháp của cả phim với video mẫu của phong cách: phân bố bước đổi cỡ ở chỗ cắt, tỉ lệ cắt vào/ra, chuỗi cùng cỡ dài nhất, tỉ lệ góc máy, shot cuối; mỗi lệch kèm số của phim và khoảng của video mẫu.
- **FR-007**: Ngữ pháp cắt của video mẫu PHẢI được học bằng đo từ nhãn từng shot mẫu và lưu vào phong cách (không chép tay số), kèm bằng chứng là mã shot mẫu.
- **FR-008**: Chỉ người dùng được miễn một luật cho một shot, kèm lý do; trong việc của app, lệnh miễn bị từ chối; lỗi đã miễn vẫn hiện là "đã miễn".
- **FR-009**: Hệ thống PHẢI gợi ý 2–3 phương án (cỡ cảnh, cao độ máy, kiểu khung, hướng máy) cho mỗi shot, phương án đầu là khuyên dùng, chọn cho cả chuỗi của cảnh sao cho chuỗi khuyên dùng qua mọi luật chặn của FR-005.
- **FR-010**: Mỗi phương án PHẢI có bằng chứng: mã chuỗi shot mẫu giống nhất, khung của shot mẫu, và một dòng lý do.
- **FR-011**: Phương án cần hướng máy chưa có ảnh nền PHẢI ghi "cần ảnh nền mới" kèm vị trí và điểm nhìn đề xuất. Bối cảnh vẽ được ảnh nền mới thì: ở giai đoạn thử, Claude tự vẽ ảnh nền cho phương án khuyên dùng; ở phim thật, chỉ vẽ khi người dùng chọn phương án đó.
- **FR-012**: Phương án đã được chọn (bởi người dùng hoặc bởi Claude ở giai đoạn thử) PHẢI được ghi vào kế hoạch shot của phim và giữ khi gợi ý lại; gợi ý chuyển động máy (specs/039) dùng cỡ cảnh đã chọn.
- **FR-013**: Phong cách thiếu nhãn góc máy hoặc thiếu ngữ pháp cắt thì gợi ý PHẢI dừng và nói lệnh cần chạy.
- **FR-014**: Điểm duyệt Camera PHẢI có chế độ xem storyboard theo chuỗi (FR của US4); dấu lỗi của FR-005 hiện tại chỗ cắt và cập nhật khi đổi phương án.
- **FR-015**: Bước dựng bản cuối PHẢI từ chối khi còn lỗi luật liền mạch (vượt đường 180°, cắt giật dưới 30°, hướng nhìn/hướng đi đảo bên) chưa được người dùng miễn; lệch ngữ pháp của FR-006 chỉ báo, không chặn.

### Key Entities

- **Sơ đồ bối cảnh**: một bối cảnh của phim; mặt sàn, danh sách hướng máy, danh sách cảnh dùng bối cảnh đó.
- **Hướng máy**: vị trí máy, điểm nhìn, góc nhìn, cao độ máy, ảnh nền tương ứng (có hoặc "cần vẽ").
- **Cảnh**: đoạn shot liền nhau ở một bối cảnh; nhân vật, chỗ đứng và hướng mặt theo shot, đường hành động.
- **Chỗ cắt**: cặp shot liền nhau; bước đổi cỡ, góc lệch giữa hai hướng máy, phía so với đường, kết quả từng luật.
- **Ngữ pháp cắt của phong cách**: các phân bố đo từ video mẫu (FR-006, FR-007) và chuỗi shot mẫu theo kiểu cảnh.
- **Phương án góc máy**: cỡ cảnh, cao độ máy, kiểu khung, hướng máy, bằng chứng, lý do, cờ "cần ảnh nền mới".
- **Miễn**: shot, luật, lý do, người miễn.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trên phim thử có 4 lỗi cài sẵn (US2 Independent Test), bước kiểm báo đúng 4/4, đúng mã shot, và 0 lỗi sai trên một phim thử sạch.
- **SC-002**: Chuỗi khuyên dùng của phim demo có 0 lỗi chặn (vượt 180°, cắt giật, hướng nhìn đảo bên).
- **SC-003**: Trên phim demo, phân bố bước đổi cỡ ở chỗ cắt của chuỗi khuyên dùng nằm trong ±15 điểm phần trăm của video mẫu ở mỗi nhóm (giữ cỡ ~36 %, 1 bậc ~45 %, 2 bậc ~15 %, ≥ 3 bậc ~4 %), tỉ lệ ngang mắt ≥ 80 %, và không chuỗi cùng cỡ nào dài hơn chuỗi dài nhất ở bách phân vị 95 của video mẫu.
- **SC-004**: 100 % phương án có bằng chứng (mã shot mẫu, khung, lý do); 0 phương án được chọn tự động mà cần ảnh nền không vẽ được.
- **SC-005**: Ngữ pháp cắt học được của bright-suburb khớp số trong `camera-042.md` (bước đổi cỡ, tỉ lệ góc) trong ±2 điểm phần trăm.
- **SC-006**: Bước kiểm một phim 60 shot chạy xong trong ≤ 10 giây (không dựng hình).
- **SC-007**: Video demo của tính năng (≥ 8 shot, một bối cảnh, hội thoại hai người) được dựng xong theo chuỗi khuyên dùng và người dùng xem được bản dựng cùng ảnh sơ đồ.

## Assumptions

- Phạm vi là phim AE (có shot Blender). Phim trang web không đổi.
- Bối cảnh Blender vẽ được ảnh nền từ hướng máy mới (đã làm thế ở các phim trước); bối cảnh chỉ vẽ bằng AE thì chỉ có các hướng đã có.
- Nhân vật đứng trên mặt sàn của bối cảnh; chỗ đứng trên sơ đồ lấy từ chỗ nhân vật được đặt trên ảnh nền.
- Cỡ cảnh dùng thang của xưởng: ecu, cu, med, wide, huge, insert (insert tách riêng khỏi thang bậc).
- Ngữ pháp cắt lấy từ nhãn hai lượt đã thống nhất của specs/042; shot không thống nhất bị bỏ.
- Luật 30° dùng góc giữa hai hướng nhìn của máy trên mặt sàn.
- Điểm duyệt Camera, ảnh thử nhanh, ghi chú và gợi ý chuyển động máy giữ nguyên như specs/039; tính năng này thêm, không thay.
- Video demo dùng phong cách bright-suburb, rig ball@3 và một bối cảnh nhà có sẵn (kitchen hoặc livingroom), ở giai đoạn thử: bỏ qua các điểm duyệt giữa chừng, lấy phương án khuyên dùng, báo cuối.
