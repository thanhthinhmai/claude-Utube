# Feature Specification: Duyệt Board theo từng phần cho phim Remotion

**Feature Branch**: `075-board-parts`

**Created**: 2026-12-17

**Status**: Draft (mức Nhẹ)

**Input**: User description: "Duyệt Board theo từng phần cho phim Remotion: phim dài như coin-flip (315 shot, 15 chương) được làm từng đoạn ngắn để giữ nhất quán. Board hiện chỉ có một nút duyệt cho cả phim, và render/fix chờ cả Board. Cần chia phim thành các phần (P1, P2…), playlist theo phần trên app, mỗi phần có trạng thái, nút duyệt và ghi chú riêng; dựng video một phần chỉ cần phần đó đã duyệt; dựng cả phim cần mọi phần đã duyệt; phần đã duyệt chỉ phải duyệt lại khi shot của chính nó đổi. Phim cũ và phim không chia phần chạy y như trước."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Duyệt và dựng từng phần (Priority: P1)

Chủ xưởng làm một phim dài theo từng đoạn ngắn. Trên Board của app, phim hiện thành các playlist theo phần (P1, P2…). Mỗi phần có trạng thái riêng: chờ duyệt, đã duyệt, hoặc phải duyệt lại.

Chủ xưởng mở P1, xem từng shot, rồi chọn một trong hai việc:
- ghim ghi chú và gửi cho Claude (chỉ các shot của P1 được sửa và vẽ lại);
- duyệt P1.

Khi P1 đã duyệt, Claude dựng được video của P1, trong khi P2 vẫn đang được vẽ và soi. Sửa một shot của P2 không làm P1 phải duyệt lại.

**Why this priority**: Làm cả phim rồi mới duyệt thì một lỗi nhỏ bắt vẽ lại hàng giờ, và chủ xưởng phải xem lại cả phim. Chủ xưởng đã chọn làm phim theo đoạn ngắn để giữ nhất quán và để sửa đúng chỗ.

**Independent Test**: Chia coin-flip-sheet thành hai phần (Nhân vật, Bối cảnh), duyệt riêng phần Nhân vật, rồi:
- sửa một tấm bối cảnh: phần Nhân vật vẫn "đã duyệt", phần Bối cảnh thành "phải duyệt lại";
- dựng video các shot của phần Nhân vật: được phép;
- dựng video các shot của phần Bối cảnh: bị từ chối, kèm lý do.

**Acceptance Scenarios**:

1. **Given** một phim đã chia phần, **When** chủ xưởng mở Board trên app, **Then** mỗi phần là một playlist có tên, số shot, số lỗi chặn và nhắc, trạng thái duyệt, và một nút duyệt riêng.
2. **Given** phần P1 đã sạch và đã gửi duyệt, **When** chủ xưởng bấm duyệt P1 (hoặc duyệt trong chat), **Then** P1 thành "đã duyệt" và các phần khác giữ nguyên trạng thái.
3. **Given** P1 đã duyệt và P2 chưa, **When** Claude dựng video các shot thuộc P1, **Then** lệnh chạy. **When** dựng một shot thuộc P2, **Then** lệnh từ chối và nêu "P2 chưa duyệt".
4. **Given** P1 đã duyệt, **When** một shot của P2 đổi mã, **Then** P1 vẫn "đã duyệt". **When** một shot của P1 đổi mã, **Then** chỉ P1 thành "phải duyệt lại".
5. **Given** P1 đã duyệt, chủ xưởng ghim ghi chú trên shot của P3 rồi bấm "Send notes to Claude", **Then** Claude chỉ sửa và vẽ lại các shot có ghi chú, và P1 vẫn "đã duyệt".
6. **Given** chưa phải mọi phần đều đã duyệt, **When** dựng cả phim, **Then** lệnh từ chối và liệt kê các phần chưa duyệt.

---

### User Story 2 - Phim cũ không đổi (Priority: P1)

Phim không chia phần (mọi phim hiện có, kể cả phim After Effects) giữ đúng cách cũ: một Board, một nút duyệt, render và fix chờ cả Board.

**Why this priority**: Không được làm hỏng hay làm cũ các phim đã làm.

**Independent Test**: Kiểm trạng thái Board và cổng dựng của một phim Remotion có Board nhưng không chia phần, và của một phim AE: trước và sau thay đổi ra cùng kết quả.

**Acceptance Scenarios**:

1. **Given** một phim có Board mà không khai báo chia phần, **When** xem trên app và chạy các lệnh Board, **Then** hiện và chạy như trước (một nút duyệt cho cả Board).
2. **Given** một phim After Effects có Board, **When** chạy các lệnh Board, **Then** không có gì đổi.

### Edge Cases

- Ranh giới phần đổi sau khi đã duyệt (thêm hay bớt shot ở mép): mọi phần có danh sách shot đổi đều thành "phải duyệt lại". Phần không đổi giữ nguyên.
- Shot nằm ngoài mọi phần (khai báo thiếu): lệnh báo lỗi cấu hình và chỉ rõ shot nào. Không coi shot đó là đã duyệt.
- Hai phần trùng shot: lệnh báo lỗi cấu hình.
- Lệnh `fix` nhiều shot trải qua hai phần: cần mọi phần liên quan đã duyệt.
- Chủ xưởng duyệt cả Board một lần (phim đã chia phần): tương đương duyệt mọi phần đang sạch. Phần còn lỗi chặn thì không duyệt được.
- Ghi chú còn mở ở một phần chặn việc duyệt phần đó, không chặn phần khác.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Một phim Remotion có Board PHẢI có thể khai báo chia phần theo một trong hai cách: mỗi phần là một chương, hoặc các dải shot liền nhau có tên (ví dụ P1 = S1–S60). Không khai báo thì phim không chia phần.
- **FR-002**: Với phim đã chia phần, mỗi phần PHẢI có trạng thái riêng (chưa gửi, chờ duyệt, đã duyệt, phải duyệt lại), lượt gửi riêng và lần duyệt riêng, cùng người duyệt và thời điểm.
- **FR-003**: Một phần đã duyệt CHỈ thành "phải duyệt lại" khi dấu của chính các shot trong phần đó đổi, hoặc danh sách shot của phần đó đổi.
- **FR-004**: Gửi duyệt (`board send`, yêu cầu duyệt trên app) và xem trạng thái PHẢI làm được cho một phần. Lệnh gửi từ chối phần còn lỗi chặn hoặc ghi chú mở, và không bị chặn bởi lỗi của phần khác.
- **FR-005**: Duyệt PHẢI làm được cho một phần, trên app (nút duyệt của phần) và trong chat.
- **FR-006**: Dựng video một nhóm shot (`fix`, hoặc render một khoảng) PHẢI chỉ cần các phần chứa những shot đó đã duyệt. Dựng cả phim PHẢI cần mọi phần đã duyệt. Lệnh từ chối PHẢI nêu tên phần chưa duyệt.
- **FR-007**: Trên app, Board của phim chia phần PHẢI hiện playlist theo phần, mỗi phần kèm: tên, số shot, số lỗi chặn và nhắc, trạng thái. Nút duyệt và "Send notes to Claude" PHẢI áp cho phần đang mở.
- **FR-008**: "Send notes to Claude" PHẢI chỉ làm vẽ lại các shot có ghi chú. Phần không có shot nào đổi giữ nguyên trạng thái duyệt. Ghi chú mở chỉ chặn việc duyệt phần chứa nó.
- **FR-009**: Phim không chia phần và phim After Effects PHẢI chạy y như trước.
- **FR-010** (thêm 2026-12-17): Ghi chú ghim trên Board PHẢI nhận ảnh: dán bằng Ctrl+V hoặc nút "Add picture", tối đa 4 ảnh PNG/JPEG/WebP ≤ 10 MB mỗi ghi chú. Ảnh lưu ở `board/note-images/` của phim; `board note list` in đường dẫn ảnh để Claude mở. Board có nút "Copy notes" (chữ ghi chú, shot, chỗ ghim, đường dẫn ảnh) và "Copy picture" (ảnh của tấm đang xem có vẽ ghim) để dán vào chat.
- **FR-011** (thêm 2026-12-18): Phần đã duyệt PHẢI giữ lần duyệt khi dấu đổi mà hình không đổi (sửa chú thích hay thêm tên trong tệp dùng chung): lúc duyệt lưu bản xám thu nhỏ của mỗi ảnh; khi dấu khác, mọi ảnh của phần đã vẽ lại từ code hiện tại, kết quả soi và ghi chú mở như lúc duyệt, và từng ảnh khớp bản đã lưu thì lần duyệt chuyển sang dấu mới. Ảnh khác (kể cả một vạch 3 điểm ảnh), ảnh cũ chưa vẽ lại, hay lần duyệt có trước FR-011 thì vẫn "phải duyệt lại".
- **FR-012** (thêm 2026-12-18): Board của phim Remotion PHẢI cho xem chuyển động: `board clips <phim> [S…]` cắt mỗi shot từ video thô mới nhất thành `board/clips/S#.mp4` (960 px, có tiếng; video câm thì lấy `public/voice.wav`), chỉ cho shot mà video được vẽ từ đúng code hiện tại; app hiện trình phát dưới dải ảnh lật; clip cũ (shot đổi sau khi cắt) không hiện.

### Key Entities

- **Phần (part)**: tên (P1…, hoặc tên chương), danh sách shot liền nhau, trạng thái duyệt, lượt gửi, lần duyệt.
- **Khai báo chia phần**: thuộc về phim. Theo chương, hoặc danh sách dải shot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trên coin-flip-sheet chia hai phần, duyệt một phần rồi sửa một shot ở phần kia: phần đã duyệt giữ trạng thái "đã duyệt" trong 100 % lần thử.
- **SC-002**: Dựng video một phần đã duyệt chạy được khi các phần khác chưa duyệt. Dựng shot của phần chưa duyệt bị từ chối, kèm tên phần, trong 100 % lần thử.
- **SC-003**: Mọi phim Remotion và AE hiện có không chia phần giữ nguyên trạng thái Board và kết quả cổng dựng trước và sau thay đổi.
- **SC-004**: Chủ xưởng duyệt P1 của coin-flip trên app bằng một lần bấm, mà không cần xem các phần khác.

## Assumptions

- Chỉ áp cho phim Remotion có Board (specs/073). Board AE không đổi.
- Chia phần là tuỳ chọn của từng phim, khai báo trong tệp tập của phim. Chỉ phim khai báo mới có hành vi mới.
- Playlist theo nhóm vừa làm trên app (All · nhóm theo chương) là nền: mỗi phần hiện như một nhóm.
- Mục soi 15 điểm, ảnh lật và cách tính dấu shot (specs/054, 073) giữ nguyên. Spec này chỉ chia việc duyệt và cổng dựng theo phần.
- Không sửa `tools/remotion/refs/` hay `wi/`.
