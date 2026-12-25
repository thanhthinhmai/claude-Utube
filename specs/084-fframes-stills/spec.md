# Feature Specification: fframes vẽ mọi hình của phim Remotion

**Feature Branch**: `084-fframes-stills` · **Created**: 2026-12-25 · **Status**: Draft, chủ xưởng duyệt 2026-12-25

**Input**: "bây giờ thay đổi thành hết fframes cho nhanh thay vì remotion đi"

Thay quyết định ngày 2026-12-24 (Board và Design ở lại Remotion).

## User Stories

### US1 - Design, Animatic, Actions, Board vẽ bằng fframes (P1)
Phim có `"renderer": "fframes"` thì mọi ảnh của bốn bước này, và các ảnh kiểm của xưởng, được vẽ trên GPU không qua Chrome.

**Test độc lập**: dựng Board 39 shot (195 ảnh) của `coin-flip-ff`, so thời gian và hình với Remotion.

1. **Given** phim fframes, **When** chạy `design build`, `remotion animatic build`, `remotion actions build`, `board build`, **Then** không có Chrome nào được mở và bản ghi nêu fframes cùng tên GPU.
2. **Given** ảnh dày chi tiết (khán đài, đám đông), **When** vẽ bằng fframes, **Then** ảnh không có vết nén.
3. **Given** phim không ghi `renderer`, **When** dựng, **Then** vẫn dùng Remotion như trước.

### US2 - Camera vẽ bằng fframes (P1)
Bảng máy 2D và 3D, dữ liệu máy quay và phép kiểm mép khung không cần Chrome.

**Test độc lập**: `camboard` và `camcheck` của `blink-dollar` khi chặn Chrome.

1. **Given** phim 3D, **When** dựng bảng máy, **Then** có đủ 4 ô và chữ như bản cũ.
2. **Given** cùng phim, **When** lấy dữ liệu máy quay, **Then** số liệu bằng bản lấy qua Chrome.

### US3 - Nhiều phim cùng vẽ không làm nhau hỏng (P2)
Hiện nay lượt vẽ thứ hai báo lỗi khi lượt đầu đang giữ khoá. Khi mọi bước đều dùng fframes, việc này sẽ xảy ra thường xuyên.

1. **Given** một phim đang vẽ, **When** phim khác cần vẽ, **Then** lượt sau in tên phim đang giữ chỗ, chờ, rồi tự vẽ.

### Edge cases
- Ảnh có thành phần fframes không vẽ được: dừng, nêu tên bảng hoặc shot và thành phần đó. Không âm thầm đổi sang Remotion.
- Máy không dùng được fframes: dùng Remotion và báo, như hiện nay.
- Chương trình fframes cũ, chưa biết xuất ảnh: báo cần cập nhật và nêu lệnh.
- Ảnh trắng hoặc đen: vẫn được phát hiện và vẽ lại một lần.
- Phim mà code tự phát tiếng (`<Audio>`): phần **tiếng** vẫn qua Remotion. fframes không xử lý tiếng.

## Requirements
- **FR-001**: Với phim fframes, mọi ảnh và video (phim, Board, Design, Cam, CamEdge) PHẢI vẽ bằng fframes.
- **FR-002**: Ảnh xuất ra PHẢI không nén mất dữ liệu trước khi ghi ra định dạng của bước đó.
- **FR-003**: Một lô ảnh có khung rời rạc PHẢI vẽ trong một lần chạy.
- **FR-004**: Bảng máy 3D PHẢI vẽ được không cần trình duyệt và giữ đủ nội dung bản cũ.
- **FR-005**: Dữ liệu máy quay PHẢI lấy được không cần trình duyệt.
- **FR-006**: Lượt vẽ gặp khoá PHẢI chờ tối đa 10 phút và nêu phim đang giữ; hết hạn thì báo lỗi.
- **FR-007**: Phim không ghi fframes và máy không có fframes PHẢI giữ hành vi cũ.
- **FR-008**: Đổi bộ vẽ KHÔNG ĐƯỢC làm mất các duyệt đã có khi code không đổi.
- **FR-009**: Lệnh so sánh với Remotion (`ffcompare`) PHẢI còn dùng được.
- **FR-010**: Hiến pháp nguyên tắc VII, `CLAUDE.md` và bài hướng dẫn PHẢI cập nhật theo.

## Success Criteria
- **SC-001**: 195 ảnh Board của `coin-flip-ff` nhanh hơn Remotion ít nhất 5 lần, đo trên cùng máy.
- **SC-002**: Trên 30 ảnh mẫu của ba phim, SSIM sau khi làm mờ 2 px có trung vị ≥ 0,98 và nhỏ nhất ≥ 0,95; ảnh kém nhất được xem bằng mắt.
- **SC-003**: Design, Animatic, Camera, Actions, Board của một phim fframes chạy xong khi Chrome bị chặn.
- **SC-004**: Dữ liệu máy quay của hai phim 3D trùng bản lấy qua Chrome (sai số ≤ 0,0001).
- **SC-005**: Hai phim cùng gọi vẽ thì cả hai xong, không báo lỗi khoá.
- **SC-006**: Mọi bộ test của xưởng đạt.

## Ngoài phạm vi
Gỡ Remotion khỏi xưởng. Code phim vẫn viết bằng thư viện React của Remotion, và Remotion vẫn cần cho máy không có fframes, cho phim cũ, cho tiếng tự phát và để so sánh.
