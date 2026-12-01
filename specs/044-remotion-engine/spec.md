# Feature Specification: Remotion, dạng thứ hai của bộ máy trang web

**Feature Branch**: `044-remotion-engine`
**Created**: 2026-12-01
**Status**: Draft
**Input**: "Remotion là dạng thứ hai của bộ máy trang web (hiến pháp nguyên tắc VII, cách A, sửa nhỏ lên 4.1.0, không thêm bộ máy thứ tư). Đưa bộ dựng Remotion đang nằm ngoài git ở films/whatif-dark/wi-studio vào xưởng ở tools/remotion/kit/ giống tools/ae/kit/. Mỗi phim chọn một bộ máy chính bằng film.json → engine "remotion"; phim chỉ giữ phần riêng. Lệnh sh bin/studio rm new|build|fix|render|status; rm fix chỉ dựng lại các shot nêu tên và ghép theo khung; master ra tệp mới, không ghi đè tệp đang hard link với app. Nối vào qc theo tầng, shots.json và Fix with Claude, điểm duyệt, giao phim lên app, skill film-make, tests/remotion/run.sh. Blender làm nền cho phim Remotion là việc sau. Chuyển snowed-in và draw-real sang dạng mới. Không trộn Remotion với AE trong một phim."

## Bối cảnh

Các phim kiểu "What If" (draw-real, snowed-in, skip-sleep, rewind, see-dark, copy-paste) đang được làm bằng một xưởng phụ tự viết trong `films/whatif-dark/`:

- `wi-studio/`: dự án Remotion. Bộ dựng chung (`src/engine/`: rig nhân vật, đặt tay vào đồ vật, đám đông, bối cảnh trường, đạo cụ, máy quay, nhãn, bong bóng, chip ngày) và phần riêng mỗi tập (`src/episodes/<tập>/`).
- `wi-skill/scripts/`: các bước giọng, kế hoạch, hiệu ứng tiếng, kiểm trộn, master, bảng ảnh.

Toàn bộ nằm trong `films/`, thư mục không vào git, nên **chưa có bản lưu nào**. Nó cũng không nối vào lệnh `bin/studio`, kiểm theo tầng, điểm duyệt hay app. Mọi việc đang chạy bằng tay, và đã gây hai lỗi trong phiên 2026-12-01:

1. Sửa 5 shot mà dựng lại cả phim 15 phút. Sau đó đã làm tay cách dựng từng đoạn rồi ghép.
2. `master` ghi đè vào tệp đang hard link với kho của app, nên bản trên app bị đổi khi người dùng chưa duyệt.

Người dùng chọn **cách A** (2026-12-01): Remotion là dạng thứ hai của bộ máy "trang web dựng bằng code", vì nó vẫn là code React dựng bằng Chrome trên GPU. Xưởng vẫn có ba bộ máy. Hiến pháp sửa nhỏ lên 4.1.0.

## Clarifications

### Session 2026-12-01

- Q: Vì build nội bộ, app desktop và việc online có còn bắt khách xác nhận điều khoản Remotion trước khi dựng không? → A: Bỏ cổng xác nhận; chỉ ghi `CREDITS` và đếm lượt dựng; cổng cho khách để tính năng sau khi bán ra ngoài.
- Q: Nhóm lệnh mới đặt tên gì, khi `rm` trùng lệnh xoá tệp của shell? → A: `sh bin/studio remotion new|build|fix|render|status|uses`.
- Q: Các bước tiếng và kế hoạch của xưởng phụ What If chuyển nguyên hay thay bằng bước sẵn có của xưởng? → A: Chuyển nguyên vào xưởng, gọi qua lệnh `remotion …`; gộp với bước chung của xưởng để tính năng sau.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Bộ dựng Remotion thành phần của xưởng (Priority: P1)

Bộ dựng chung và các bước của xưởng phụ What If được chuyển vào xưởng, có trong git và có lệnh. Phim chọn Remotion bằng một dòng trong tệp cấu hình phim. Thư mục phim chỉ còn phần riêng của nó (các shot, dòng thời gian, giọng, tiếng, kết quả). Người làm phim chạy lệnh của xưởng để tạo phim mới, xem trạng thái, dựng toàn phim trên GPU.

**Why this priority**: Không có bước này thì code bộ dựng có thể mất bất cứ lúc nào, và mọi phần sau không có chỗ để nối vào.

**Independent Test**: Trên một máy sạch (sao chép repo, cài phụ thuộc bằng lệnh của xưởng): tạo phim Remotion mới từ mẫu, dựng ra video, và video có đủ số khung theo dòng thời gian. Bộ dựng chung không bị chép vào thư mục phim.

**Acceptance Scenarios**:

1. **Given** repo vừa sao chép, **When** người dùng chạy lệnh cài phụ thuộc Remotion rồi `remotion status`, **Then** lệnh báo rõ Remotion, Chrome GPU và phụ thuộc đã sẵn sàng hay còn thiếu gì.
2. **Given** một phim tạo bằng `remotion new <tên>`, **When** xem thư mục phim, **Then** chỉ có phần riêng của phim (cấu hình bộ máy `"remotion"`, tệp shot, dòng thời gian), còn bộ dựng chung được dùng từ chỗ chung của xưởng.
3. **Given** máy có GPU, **When** chạy `remotion render <tên>`, **Then** video được dựng trên GPU. Nếu Chrome rơi về dựng bằng CPU thì lệnh dừng và báo, không lặng lẽ dựng chậm.
4. **Given** phim cấu hình bộ máy `"remotion"`, **When** gọi lệnh của bộ máy khác (`ae …`, `render` của trang web cũ), **Then** lệnh từ chối và chỉ sang lệnh đúng; và ngược lại.
5. **Given** một bộ máy chung đổi (ví dụ sửa rig), **When** người dùng hỏi phim nào dùng phần đó, **Then** xưởng liệt kê được các phim và shot bị ảnh hưởng.

---

### User Story 2 - Sửa vài shot mà không dựng lại cả phim (Priority: P1)

Người dùng hay ghi chú phim chỉ ra vài shot sai. Xưởng dựng lại **đúng các shot đó** theo khung của dòng thời gian, ghép vào video hiện có, giữ nguyên tiếng, kiểm đủ số khung, và giữ bản trước để so sánh. Shot đổi độ dài, hoặc phần chung đổi, thì xưởng báo phải dựng lại toàn phim thay vì ghép sai.

**Why this priority**: Đây là việc lặp lại nhiều nhất khi sửa phim, và là lỗi người dùng đã phàn nàn trực tiếp.

**Independent Test**: Trên phim mẫu, sửa 2 shot rồi chạy `remotion fix <phim> S20,S25`: chỉ các khung của hai shot đó được dựng; video mới có cùng số khung và cùng tiếng như cũ; các khung ngoài hai shot giống hệt bản cũ (so ảnh, sai khác chỉ do nén); bản trước vẫn còn.

**Acceptance Scenarios**:

1. **Given** phim đã dựng và hai shot vừa sửa, **When** chạy `remotion fix <phim> S20,S25`, **Then** chỉ khung của S20, S25 được dựng, rồi ghép theo khung vào video cũ; tiếng lấy lại từ video cũ; số khung đúng bằng dòng thời gian.
2. **Given** dòng thời gian đổi độ dài một shot kể từ lần dựng trước, **When** chạy `remotion fix`, **Then** lệnh từ chối ghép, nêu shot đổi độ dài và đề nghị `remotion render`.
3. **Given** `remotion fix` xong, **When** người dùng muốn xem bản trước, **Then** bản ngay trước còn nguyên (chỉ giữ một bản trước).
4. **Given** người dùng không nêu shot, **When** chạy `remotion fix <phim>` sau khi sửa tệp shot, **Then** xưởng tự tìm các shot có code đổi kể từ lần dựng trước và đề xuất danh sách, chưa dựng khi người dùng chưa đồng ý.

---

### User Story 3 - Bản trên app chỉ đổi khi người dùng duyệt (Priority: P1)

Hoàn thiện tiếng (hiệu ứng, trộn, master) luôn ghi ra **tệp mới**, không ghi vào tệp cũ. Tệp đã giao lên app không bao giờ bị đổi gián tiếp. Bản trên app chỉ đổi qua lệnh thay phim của xưởng, sau khi người dùng duyệt, và vẫn giữ một bản trước cho nút "Watch the previous version".

**Why this priority**: Lỗi đã xảy ra thật (2026-12-01): bản v4 lên app khi người dùng chưa xem.

**Independent Test**: Giao phim mẫu lên app, sửa một shot, `remotion fix` rồi hoàn thiện tiếng: tệp trên app giữ nguyên nội dung (cùng mã băm) cho tới khi chạy lệnh thay phim.

**Acceptance Scenarios**:

1. **Given** phim đã giao lên app, **When** chạy hoàn thiện tiếng lần nữa, **Then** tệp kết quả mới khác tệp đã giao (khác inode), và tệp trên app không đổi.
2. **Given** người dùng duyệt bản mới, **When** chạy `film replace`, **Then** app có bản mới, và bản cũ thành "bản trước".

---

### User Story 4 - Phim Remotion đi đủ luồng làm phim của xưởng (Priority: P2)

Phim Remotion dùng chung các bước sẵn có như phim bộ máy khác: kịch bản được chấm, giọng, kiểm theo tầng, điểm duyệt, giao phim, gói đăng, sửa theo ghi chú. Remotion chỉ lo phần hình.

**Why this priority**: Có bước này thì phim Remotion mới được kiểm và duyệt như phim khác, nhưng P1 đã đủ để làm và sửa phim.

**Independent Test**: Làm phim mẫu từ kịch bản tới giao lên app chỉ bằng lệnh `bin/studio` và skill `film-make`: các tầng kiểm chạy được, các điểm duyệt Script, Shots, Mix hiện trên app, và nút "Fix with Claude" tạo việc sửa đúng shot.

**Acceptance Scenarios**:

1. **Given** phim Remotion có dòng thời gian, **When** chạy kiểm tầng 1 (kế hoạch) và tầng 2 (ảnh mỗi shot), **Then** các luật sẵn có (cắt giữa câu, độ dài shot, lặng, khung phẳng, tối, cháy, `still_person`) chạy trên phim Remotion với mã shot đúng.
2. **Given** phim đã dựng, **When** chạy kiểm tầng 4, **Then** có độ chuyển động từng shot, tỉ lệ khung đứng yên, âm lượng và các shot yếu, kèm thời điểm.
3. **Given** phim đã dựng, **When** giao lên app, **Then** app có video, ảnh bìa và `shots.json` (mã shot, thời điểm) để ghim ghi chú theo shot.
4. **Given** người dùng ghim ghi chú trên vài shot và bấm "Fix with Claude", **When** Claude làm việc sửa, **Then** chỉ các shot đó được dựng lại (US2) và trả lời từng ghi chú như phim bộ máy khác.
5. **Given** các điểm duyệt đang bật cho phim, **When** tới Shots, **Then** người dùng xem bảng ảnh các shot trước khi dựng toàn phim; `remotion render` chờ duyệt như `render` của trang web cũ.

---

### User Story 5 - Remotion trên app desktop và việc online (Priority: P2)

App desktop (cài từ bộ cài) có sẵn bộ máy Remotion và làm phim Remotion như trên máy chủ xưởng. Việc online của xưởng cũng dựng được phim Remotion, và mỗi lượt dựng được đếm.

**Why this priority**: Người dùng muốn dùng Remotion ở mọi nơi (2026-12-01), nhưng phần này cần P1 xong trước.

**Independent Test**: Cài app từ bộ cài lên máy sạch, làm phim Remotion mẫu và dựng ra video. Chạy một việc online có phim Remotion: việc xong và bộ đếm lượt dựng tăng 1.

**Acceptance Scenarios**:

1. **Given** app vừa cài từ bộ cài, **When** dựng phim Remotion mẫu, **Then** dựng được mà không cần cài thêm gì ngoài bộ cài.
2. **Given** một việc online có phim Remotion, **When** việc chạy xong, **Then** bộ đếm lượt dựng của tháng tăng đúng số lượt.
3. **Given** máy Client của specs/018, **When** làm phim Remotion, **Then** việc dựng chạy trên Host như các bộ máy khác.
4. **Given** màn hình giấy phép của app, **When** mở, **Then** có Remotion và điều khoản của nó.

---

### User Story 6 - Chuyển hai phim mẫu (Priority: P2)

Hai phim snowed-in và draw-real được chuyển sang dạng mới để kiểm bộ máy. Dựng lại bằng lệnh của xưởng phải ra hình giống bản đã duyệt.

**Why this priority**: Đây là bài kiểm thật cho P1 và P4. Hai phim này đã có bản đã duyệt để so.

**Independent Test**: Với mỗi phim, dựng bằng lệnh của xưởng rồi so với bản đã giao: cùng số khung, và ảnh mẫu ở mỗi shot giống nhau (sai khác chỉ do nén).

**Acceptance Scenarios**:

1. **Given** snowed-in đã chuyển, **When** `remotion render snowed-in`, **Then** video cùng số khung với bản v4, và ảnh giữa mỗi shot giống bản v4.
2. **Given** draw-real đã chuyển, **When** `remotion render draw-real`, **Then** tương tự so với bản v2 đã giao.
3. **Given** hai phim đã chuyển, **When** xem thư mục cũ `films/whatif-dark/wi-studio`, **Then** xưởng không còn cần nó cho hai phim này. Các tập khác (skip-sleep, rewind, see-dark, copy-paste) vẫn dựng được ở chỗ cũ cho tới khi được chuyển.

---

### Edge Cases

- Máy không có GPU hoặc Chrome GPU không chạy: `remotion render` và `remotion fix` dừng với hướng dẫn, trừ khi người dùng bật dựng bằng CPU trong cấu hình (như `config render software` của bộ máy trang web).
- `remotion fix` với mã shot không có trong dòng thời gian: báo mã sai, không dựng gì.
- `remotion fix` khi chưa có video cũ: báo phải `remotion render` trước.
- Đang dựng thì bị ngắt: lần chạy sau làm tiếp từ đoạn chưa xong, không làm hỏng video cũ.
- Hai shot liền nhau cùng sửa: ghép thành một đoạn, không để hở hay trùng khung ở chỗ nối.
- Shot nằm ở đầu hoặc cuối phim: ghép đúng, tổng số khung không đổi.
- Phim có `film.json` ghi bộ máy lạ hoặc thiếu tệp dòng thời gian: báo lỗi rõ.
- Bộ dựng chung đổi sau khi phim đã dựng: `remotion status <phim>` báo phim đó "cũ so với bộ dựng" và các shot dùng phần đổi.

## Requirements *(mandatory)*

### Functional Requirements

**Bộ máy và cấu trúc**

- **FR-001**: Hiến pháp PHẢI ghi Remotion là dạng thứ hai của bộ máy "trang web dựng bằng code" (bản 4.1.0). Số bộ máy vẫn là ba; nguyên tắc "mọi hình do code của xưởng hoặc Claude viết, không dùng AI tạo ảnh" áp dụng cho Remotion.
- **FR-002**: Bộ dựng chung (nhân vật, đặt tay vào đồ vật, đám đông, bối cảnh, đạo cụ, máy quay, nhãn, bong bóng, chip ngày, phông) PHẢI nằm ở một chỗ chung của xưởng trong git, không chép vào từng phim.
- **FR-003**: Các bước riêng của xưởng phụ What If (giọng, kế hoạch shot, hiệu ứng tiếng, kiểm trộn, master, bảng ảnh, đo chuyển động) PHẢI được chuyển nguyên vào xưởng cùng bộ dựng và gọi qua lệnh `remotion …`, cho ra cùng kết quả như hiện nay. Gộp với các bước chung của xưởng (voice make, bộ trộn của thư viện) nằm ngoài tính năng này.
- **FR-004**: Tệp cấu hình phim PHẢI nhận bộ máy `"remotion"`, bên cạnh `"page"` và `"ae"`. Mỗi phim đúng một bộ máy chính. Phim Remotion KHÔNG trộn shot After Effects. Blender cho phim Remotion nằm ngoài tính năng này.
- **FR-005**: Lệnh của mỗi bộ máy PHẢI từ chối phim của bộ máy khác và chỉ ra lệnh đúng.
- **FR-006**: Thư mục phim Remotion chỉ giữ phần riêng: cấu hình, tệp shot, dòng thời gian (mã shot, khung đầu, khung cuối), giọng, tiếng và kết quả.

**Lệnh**

- **FR-007**: `remotion new <phim>` PHẢI tạo phim Remotion từ mẫu, dựng được ngay ra một video ngắn.
- **FR-008**: `remotion status [<phim>]` PHẢI báo phụ thuộc, GPU, và với một phim: đã dựng chưa, có cũ so với tệp shot hay bộ dựng chung không, đang chờ điểm duyệt nào.
- **FR-009**: `remotion build <phim>` PHẢI kiểm kiểu code và dựng ảnh mẫu mỗi shot (không dựng video), để xem nhanh và cho tầng 2.
- **FR-010**: `remotion render <phim>` PHẢI dựng toàn phim trên GPU, chia đoạn, làm tiếp được khi bị ngắt, kiểm khung đen và đủ số khung. Rơi về dựng bằng CPU thì dừng, trừ khi cấu hình cho phép.
- **FR-011**: `remotion fix <phim> <S…>` PHẢI chỉ dựng các khung của shot nêu tên, ghép theo khung vào video hiện có, lấy lại tiếng từ video cũ, kiểm tổng số khung, giữ một bản trước. Shot đổi độ dài thì từ chối và đề nghị `remotion render`. Không nêu shot thì đề xuất các shot có code đổi.
- **FR-012**: Xưởng PHẢI liệt kê được phim và shot dùng một phần của bộ dựng chung bằng `remotion uses` (giống `ae uses`).

**Tiếng và giao phim**

- **FR-013**: Hoàn thiện tiếng PHẢI ghi ra tệp mới. KHÔNG ĐƯỢC ghi vào tệp có liên kết cứng với kho của app.
- **FR-014**: Bản trên app chỉ đổi qua `film replace`, sau khi người dùng duyệt, và giữ đúng một bản trước.
- **FR-015**: Giao phim Remotion lên app PHẢI kèm ảnh bìa và `shots.json` lấy từ dòng thời gian.

**Nối vào luồng sẵn có**

- **FR-016**: Kiểm tầng 1, 2, 3, 4 PHẢI chạy trên phim Remotion với mã shot từ dòng thời gian, gồm `still_person` và đo chuyển động từng shot.
- **FR-017**: Điểm duyệt Script, Voice, Shots, Mix, Publish PHẢI dùng được cho phim Remotion như phim trang web. `remotion render` chờ điểm Shots nếu nó đang bật.
- **FR-018**: "Fix with Claude" và `notes` PHẢI chạy với phim Remotion, sửa bằng `remotion fix`.
- **FR-019**: Skill `film-make` PHẢI có mục "Phim Remotion" (khi nào chọn, các lệnh, sửa từng shot, giao phim). `CLAUDE.md` và `tools/CLAUDE.md` ghi lệnh mới.
- **FR-020**: PHẢI có bộ test `tests/remotion/run.sh`, chạy không cần mạng và không tốn tiền, gồm ghép theo khung, từ chối khi shot đổi độ dài, master không đụng tệp đã giao, và lệnh từ chối sai bộ máy.

**Chuyển phim**

- **FR-021**: snowed-in và draw-real PHẢI được chuyển sang dạng mới. Dựng lại PHẢI cùng số khung với bản đã giao và giống ảnh ở mỗi shot.
- **FR-022**: Các tập What If khác PHẢI vẫn dựng được ở chỗ cũ cho tới khi được chuyển. Tính năng này không xoá thư mục cũ.

**Phạm vi dùng Remotion** (người dùng chốt 2026-12-01: dùng ở mọi nơi)

- **FR-023**: Bộ máy Remotion PHẢI dùng được ở cả ba nơi: máy của chủ xưởng, app desktop (đóng sẵn trong bộ cài, specs/016, cả Host và Client của specs/018), và việc online của xưởng cho khách (worker của specs/006–009).
- **FR-024**: Giấy phép Remotion không phải mã nguồn mở (miễn phí cho cá nhân và tổ chức ≤ 3 người). Xưởng là bản nội bộ, thuộc diện miễn phí. Vì vậy:
  - `CREDITS` và màn hình giấy phép của app PHẢI ghi Remotion cùng điều khoản của nó.
  - Việc online PHẢI đếm số lượt dựng Remotion theo tháng (chỉ để đối chiếu, không chặn việc nào).
  - Không có cổng xác nhận điều khoản cho khách trong tính năng này. Khi bán xưởng ra ngoài, cổng đó là một tính năng riêng.
  - Xưởng KHÔNG ĐƯỢC tự mua, cấp hay giả lập giấy phép Remotion thay ai.
- **FR-025**: Bản Remotion ghim trong xưởng PHẢI là bản 4.x mà điều khoản trên áp dụng. Lên Remotion 5 (điều khoản đổi) phải đi quy trình spec-kit và đọc lại giấy phép.

### Key Entities

- **Phim Remotion**: một phim có bộ máy `"remotion"`, có tệp shot, dòng thời gian, giọng, tiếng và các bản video (raw, bản cuối, bản trước).
- **Dòng thời gian**: danh sách shot theo thứ tự, mỗi shot có mã, khung đầu, khung cuối (không gồm khung cuối), tổng khung, fps. Là nguồn cho ghép theo khung, `shots.json` và mã shot của các tầng kiểm.
- **Bộ dựng chung**: các phần hình dùng lại giữa phim, có phiên bản để biết phim nào cũ so với nó.
- **Lần dựng**: ghi lại cho mỗi video: các shot đã dựng, dấu của tệp shot và của bộ dựng chung lúc dựng, GPU hay CPU. Dùng cho `remotion status` và đề xuất của `remotion fix`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Sửa 2 shot của một phim dài 2 phút mất dưới 3 phút từ lệnh tới video đã ghép. Dựng lại toàn phim mất khoảng 9 phút.
- **SC-002**: Sau `remotion fix`, 100% khung ngoài các shot đã sửa giống bản cũ (sai khác chỉ do nén), và tổng số khung đúng bằng dòng thời gian.
- **SC-003**: 0 lần tệp trên app đổi nội dung khi chưa chạy lệnh thay phim, kiểm bằng mã băm trong test.
- **SC-004**: Hai phim mẫu dựng lại bằng lệnh của xưởng có cùng số khung và ảnh giữa mỗi shot giống bản đã giao (48/48 shot cho snowed-in, đủ shot cho draw-real).
- **SC-005**: Bộ dựng chung và các bước What If có trong git; xoá thư mục phim mẫu rồi tạo lại bằng `remotion new` không mất phần chung nào.
- **SC-006**: Một phim Remotion đi từ kịch bản tới giao lên app chỉ bằng lệnh `bin/studio` và skill `film-make`, không cần lệnh tay ngoài xưởng.
- **SC-007**: Năm bộ test sẵn có vẫn đạt sau khi thêm bộ máy.
- **SC-008**: Trên app desktop cài từ bộ cài lên máy sạch, phim Remotion mẫu dựng được mà không cần cài thêm.
- **SC-009**: Mỗi lượt dựng Remotion của việc online được đếm; tổng tháng khớp số việc đã chạy.

## Assumptions

- Remotion là phụ thuộc npm của dự án, cài bằng lệnh `deps` của xưởng, không phải phần mềm hệ thống. Chrome GPU dùng bản xưởng đã có (`deps gpu`, `tools/render/chrome-gpu.sh`).
- Phiên bản Remotion được ghim như trong `wi-studio` hiện tại (4.0.530).
- Giọng, hiệu ứng tiếng và master của phim What If giữ cách làm hiện tại. Gộp với bộ trộn tiếng của thư viện là việc sau.
- Không dùng ElevenLabs khi người dùng chưa duyệt. Kiểm bằng giọng Kokoro.
- Phong cách và luật kênh của What If giữ nguyên. Tính năng này không đổi hình của phim, chỉ đổi chỗ để code và cách chạy.
- App đang chạy trên máy này (`sh bin/studio app start`), app desktop của khách và worker online dùng cùng lệnh `remotion …`.
- Xưởng là bản người dùng tự build dùng nội bộ (2026-12-01), thuộc diện miễn phí của Remotion (cá nhân hoặc tổ chức ≤ 3 người). Việc đếm lượt dựng online chỉ để đối chiếu, không chặn việc nào.
- Điều khoản Remotion đọc ngày 2026-12-01 ở remotion.dev/docs/license (FAQ, Terms, LICENSE.md của bản 4.0.524). Trường hợp chưa rõ (nhóm nhiều pháp nhân, SaaS) thì chủ xưởng hỏi trực tiếp Remotion; xưởng chỉ ghi điều khoản vào CREDITS.
