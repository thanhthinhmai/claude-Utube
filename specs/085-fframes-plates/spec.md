# Feature Specification: Nền Blender cho phim Remotion vẽ bằng fframes

**Feature Branch**: `085-fframes-plates` · **Created**: 2026-12-25 · **Status**: Đã duyệt (chủ xưởng, 2026-12-25), sau hai lần phản biện độc lập · **Mức**: Đầy đủ

**Input**: "Phim đi đường dựng fframes nạp được ảnh nền (plate Blender, JPG/PNG) của chính phim: nền tĩnh và nền 3D theo khung, nhân vật vẽ phẳng đè lên; dùng được ở mọi hình, dựng lại từng phần rồi ghép như hiện nay, thiếu ảnh thì dừng và báo rõ, không ra khung trống. Phim không dùng ảnh thì y hệt trước."

**Bối cảnh**: demo 30 giây theo kênh TOI-Histoire (nhân vật phẳng trong bối cảnh 3D) chạy bằng một bản fframes tự sửa ngoài xưởng, vẽ cả phim một lượt và ghi đè bản cũ. Tính năng này đưa cách làm đó vào quy trình của xưởng.

## Sáu quyết định
Agent độc lập thứ hai (2026-12-25) đồng ý cả sáu, có điều kiện ở A và D (đã đưa vào bảng). A–D là lựa chọn kỹ thuật và phạm vi. E và F do chủ xưởng quyết: **2026-12-25 đồng ý E; F để lại sau.**

| # | Câu hỏi | Đề xuất |
|---|---|---|
| A | Dựng nền Blender từ đâu? | Bản đầu: chỉ từ chat hoặc dòng lệnh trên máy của chủ xưởng. Việc chạy trong app dùng được nền đã dựng, chưa dựng nền mới, vì app chưa có cầu nối Blender. Điều kiện: đưa được nền sang phim đang làm dở trên app (FR-011) |
| B | Phim đang bật máy quay 3D của bộ dựng (`withCam`) có dùng nền Blender không? | Bản đầu: không, báo lỗi rõ. Hai loại máy quay dùng hai hệ không gian khác nhau |
| C | Ảnh không do Blender của phim sinh ra (ảnh chụp, ảnh tải về)? | Ngoài phạm vi |
| D | Nghiệm thu bằng cả demo hay một phần? | Đủ 14 góc máy, phép đo chỗ đứng (SC-008) và 3 shot thật: một nền theo khung, một shot có đồng hồ không bắt đầu từ 0 hoặc chiếu ngược, một cảnh trong nhà; một shot đi qua bản phim trên app. Chuyển cả 19 shot là viết lại nhân vật, để thành việc riêng |
| E | Sửa hiến pháp VII (4.5.0) cho phim Remotion dùng **ảnh nền** Blender? | Có |
| F | Khi nào phát hành bộ cài có chương trình fframes mới? | Sau khi gộp và chạy ổn trên máy chủ xưởng |

## User Scenarios & Testing

### US1 - Phim dùng ảnh nền vẽ được ở mọi bước (P1)
Phim đặt ảnh nền trong thư mục của mình. Design, Animatic, Camera, Actions, Board, ảnh kiểm và video đều hiện đúng nền đó, nhân vật nằm đè lên đúng chỗ đứng.

**Vì sao P1**: thiếu phần này thì không làm được phong cách này trong xưởng.

**Test độc lập**: một phim thử có nền tĩnh, nền theo khung, shot không nền, shot bắt đầu giữa chừng và shot chiếu ngược. Dựng Board và video rồi so với cùng phim vẽ bằng Remotion.

1. **Given** phim có nền tĩnh, **When** dựng Board và video, **Then** nền hiện đủ ở mọi khung của shot.
2. **Given** shot có nền theo khung, **When** dựng video, **Then** ảnh đi theo **đồng hồ của shot** (kể cả shot bắt đầu giữa chừng, chiếu ngược, hay ảnh khung chính trên Board), và chân nhân vật không trượt trên mặt đất.
3. **Given** phim không dùng ảnh nền, **When** dựng, **Then** hình và các duyệt đã có y như trước.

### US2 - Dựng bối cảnh Blender ngay trong phim (P1)
Người làm phim viết bối cảnh bằng code trong phim, chạy một lệnh, nhận ảnh nền kèm số liệu máy quay. Chỉ bối cảnh hay góc máy đã đổi mới dựng lại.

**Vì sao P1**: có số liệu máy quay thì nhân vật mới đứng đúng chỗ. Không có lệnh thì nền phải làm tay ngoài xưởng như demo.

**Test độc lập**: dựng 14 góc máy của demo (3 script bối cảnh) bằng lệnh mới, đổi một góc máy, chạy lại.

1. **Given** bối cảnh có nhiều góc máy, **When** chạy lệnh, **Then** mỗi góc có ảnh và số liệu máy đi kèm.
2. **Given** chỉ một góc máy đổi, **When** chạy lại, **Then** chỉ góc đó được dựng.
3. **Given** không có GPU cho Blender, **When** chạy, **Then** dừng và báo, không dựng bằng CPU.
4. **Given** giọng thu lại làm shot dài hơn nền theo khung, **When** xem trạng thái, **Then** xưởng nêu góc máy nào thiếu bao nhiêu khung.
5. **Given** đang ở trong việc của app, **When** chạy lệnh dựng nền, **Then** dừng và nói phải dựng từ chat hoặc dòng lệnh.
6. **Given** phim trên app đang làm dở, chưa có video hoàn chỉnh, **When** nền dựng xong ở dự án, **Then** một lệnh đưa code và nền sang app, việc trên app đi tiếp; app có sửa chưa kéo về thì từ chối.

### US3 - Sửa một chỗ chỉ dựng lại phần đó (P2)
Đổi nền hoặc shot nào thì chỉ những **đoạn vẽ** (khoảng 10 giây) chứa shot đó được vẽ lại, ghép đúng khung, giữ một bản trước.

**Test độc lập**: thay một ảnh nền dùng ở 2 trên 19 shot, chạy lệnh sửa, so từng khung với bản trước.

1. **Given** phim đã dựng, **When** một ảnh nền đổi, **Then** xưởng nêu đúng những shot dùng ảnh đó và chỉ dựng lại các đoạn vẽ chứa chúng.
2. **Given** ảnh nền đổi, **When** mở các bước trên app, **Then** Design, Animatic, Camera, Board và Video chỉ mất duyệt ở bảng hay shot dùng ảnh đó.

### Edge Cases
- Ảnh thiếu, hỏng, sai loại hoặc nằm ngoài thư mục phim: dừng **trước khi vẽ**, nêu tên ảnh và shot.
- Shot dài hơn số ảnh của nền theo khung: dừng, nêu shot, số khung cần và số ảnh có. Không lặp khung cuối.
- Nhiều ảnh trong một lần dựng: xưởng tự chia lượt nạp ảnh, kể cả bên trong một shot dài. Ranh giới đoạn vẽ không đổi theo số ảnh.
- Ảnh viết tay trong code, không qua thành phần nền: đường fframes dừng và nêu shot. Phim Remotion cũ vẽ như trước.
- Shot gọi góc máy bằng tên ghép lúc chạy (xưởng không theo dõi được thay đổi): dừng và nêu shot.
- Điểm đặt nhân vật nằm sau lưng máy: dừng, nêu góc máy và toạ độ.
- Phim khổ dọc 9:16: ảnh và tiêu cự tính theo khổ của phim.
- Phim bật máy quay 3D dùng nền Blender: dừng và nói rõ chưa hỗ trợ (quyết định B).
- Lưu phim có nền Blender thành mẫu: dừng và nói rõ chưa hỗ trợ.
- Thêm nền vào phim đã duyệt: lần đầu mọi shot vẽ lại và Design mất duyệt một lần. Lệnh báo trước điều này.
- Chương trình fframes cũ chưa biết ảnh nền: báo cần cập nhật và nêu lệnh.
- Máy không dùng được fframes: vẽ bằng Remotion, có đủ nền.

## Requirements

### Functional Requirements
- **FR-001**: Phim PHẢI dùng được ảnh nền JPG và PNG do lệnh dựng nền của chính phim sinh ra.
- **FR-002**: Xưởng PHẢI hỗ trợ nền tĩnh (một ảnh cả shot) và nền theo khung (mỗi nhịp đồng hồ của shot một ảnh).
- **FR-003**: Mọi hình của phim (Design, Animatic, Camera, Actions, Board, ảnh kiểm, video) PHẢI hiện nền giống nhau.
- **FR-004**: Mỗi ảnh nền từ Blender PHẢI kèm số liệu máy quay, và nhân vật đặt theo vị trí tính bằng mét trong bối cảnh.
- **FR-005**: Trước khi vẽ, xưởng PHẢI kiểm mọi ảnh cần dùng. Có lỗi thì dừng và nêu tên ảnh, tên shot. Riêng máy vẽ bằng Remotion, lỗi chọn khung chỉ biết được lúc vẽ: khi đó vẫn dừng, nêu đúng shot và không thay video cũ.
- **FR-006**: Mỗi lượt vẽ PHẢI chỉ nạp ảnh nó dùng, và tổng ảnh nạp có trần. Quá trần thì tự chia lượt, không đổi ranh giới đoạn vẽ.
- **FR-007**: Đổi một ảnh nền PHẢI làm cũ đúng các shot và bảng Design dùng nó, ở mọi bước có duyệt. Shot khác giữ nguyên.
- **FR-008**: Sửa shot nào PHẢI chỉ vẽ lại đoạn vẽ chứa shot đó, ghép đúng khung và giữ một bản trước, kể cả khi video được ghép từ các phần đã duyệt.
- **FR-009**: PHẢI có một lệnh dựng nền từ code bối cảnh của phim, chỉ dựng góc máy đã đổi, chỉ chạy trên GPU.
- **FR-010**: Phim không dùng ảnh nền PHẢI giữ nguyên hình, các duyệt và thời gian dựng.
- **FR-011**: Đưa phim qua lại giữa thư mục dự án và app PHẢI mang theo ảnh nền và code bối cảnh, **kể cả phim chưa có video hoàn chỉnh**, và không được đè sửa đổi của app.
- **FR-012**: Lưu mẫu từ phim có nền Blender PHẢI dừng với lời báo rõ. Mẫu có nền là việc sau.
- **FR-013**: Mọi ảnh nền PHẢI do code của xưởng hoặc của phim sinh ra. Không dùng AI tạo ảnh.
- **FR-014**: Hiến pháp nguyên tắc VII, `CLAUDE.md`, skill làm phim và bài hướng dẫn PHẢI cập nhật theo.

### Key Entities
- **Bối cảnh**: một không gian 3D viết bằng code (phố, phòng ngủ, cổng nhà máy), có một hoặc nhiều góc máy.
- **Ảnh nền**: hình của một góc máy, tĩnh hoặc một chuỗi theo khung.
- **Số liệu máy quay**: vị trí, hướng và tiêu cự của góc máy, dùng để đặt nhân vật.
- **Góc máy**: một máy quay trong bối cảnh, cho một nền tĩnh hoặc một nền theo khung; nhiều shot dùng chung được.
- **Đoạn vẽ**: vài shot liền nhau, khoảng 10 giây, là đơn vị vẽ lại và ghép.
- **Phần**: đoạn 45–90 giây của quy trình đầy đủ, là đơn vị duyệt. Tính năng này không đổi cách chia phần.

## Success Criteria
- **SC-001**: 14 góc máy của demo dựng lại bằng lệnh của xưởng; 3 shot (nền tĩnh, nền theo khung, trong nhà) chạy trọn từ Design đến video, không dùng chương trình ngoài.
- **SC-002**: Trên 20 khung có nền, hình vẽ bằng fframes giống bản Remotion: SSIM sau khi làm mờ 2 px có trung vị ≥ 0,98 và nhỏ nhất ≥ 0,95. Khung kém nhất được xem bằng mắt.
- **SC-003**: Sửa một shot bằng lệnh sửa: mọi khung ngoài đoạn vẽ chứa shot đó giữ nguyên từng khung. Đúng cả với video ghép từ các phần, và cả khi một góc máy vừa đổi từ tĩnh sang theo khung.
- **SC-004**: Hai ca nặng nhất chạy xong trên máy chủ xưởng: lô Board 1 500 ảnh khác nhau, và một lần sửa 6 đoạn vẽ toàn nền theo khung, trong đó có một shot 12 giây. Bộ nhớ (RAM và GPU) trở về gần mức đầu sau mỗi lượt nạp. RAM của chương trình vẽ không quá 6 GB, không báo cạn bộ nhớ GPU.
- **SC-005**: Mười kiểu lỗi ảnh thử nghiệm (thiếu, hỏng, sai tên, thiếu khung, ngoài thư mục…) đều bị chặn trước khi vẽ, không ra khung trống.
- **SC-006**: Phim cũ không dùng ảnh nền: mọi mã theo dõi thay đổi giống hệt trước, không mất duyệt nào, lần sửa kế tiếp không phải vẽ lại cả phim.
- **SC-007**: Mọi bộ test của xưởng đạt.
- **SC-008**: Cảnh thử có các mốc ở toạ độ mét biết trước: chỗ đặt nhân vật lệch tâm mốc trong ảnh không quá 2 px, với nền tĩnh và nền theo khung (khung đầu, giữa, cuối), ảnh vừa khung và ảnh rộng 1,15 lần.

## Assumptions
- Chủ xưởng đồng ý sửa hiến pháp VII (quyết định E). Bản hiện tại viết phim trang web "chỉ dùng một bộ máy, không trộn", nên chưa cho phim Remotion dùng nền Blender.
- Blender chỉ làm nền. Nhân vật, chữ và đồ vật cử động vẫn vẽ bằng code của phim.
- Máy thật sự đi trong không gian chỉ có ở shot dùng nền theo khung. Shot khác là đẩy, lia trên ảnh tĩnh.
- Bản riêng của demo ở ngoài xưởng giữ lại để so sánh đến khi đạt SC-001.

## Ngoài phạm vi
- Mẫu phim (template) có nền Blender; bước Camera đọc số liệu máy của Blender (bước này vẫn đo phần đẩy 2D như phim phẳng); cảnh báo ảnh nhỏ khi đẩy cận.
- Cầu nối Blender cho app desktop (quyết định A) và chuyển trọn 19 shot của demo (quyết định D).
- Shot Blender trọn vẹn (nhân vật 3D, đám đông) và shot After Effects trong phim Remotion.
- Dùng video làm nền. Ánh sáng hay bóng của Blender đổ lên nhân vật.
- Duyệt hay lưu phong cách TOI-Histoire: việc của luồng học phong cách.
- Phát hành bộ cài app mới: quyết định riêng của chủ xưởng.
