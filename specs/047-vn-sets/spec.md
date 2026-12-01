# Feature Specification: Bối cảnh Blender kiểu Việt

**Feature Branch**: `047-vn-sets`
**Created**: 2026-12-01
**Status**: Draft
**Mức**: Nhẹ
**Input**: "Phần x, warning thì vẽ bổ sung". Phim tiếng Việt của kênh bright-suburb (tập 1 "Nếu tiếng cười của bạn lây sang mọi người?") cần bối cảnh Việt hoá. Bộ dựng chung `tools/blender/kit/sets/` đang có 7 bối cảnh kiểu Mỹ; còn thiếu 6 bối cảnh của kịch bản.

## User Scenarios & Testing

### User Story 1: Phim tiếng Việt có đủ bối cảnh Việt (Priority: P1)

Claude viết shot Blender cho phim What If tiếng Việt. Mỗi cảnh trong kịch bản có một bối cảnh đúng chỗ, đúng kiểu Việt Nam. Script của shot chỉ gọi `k.set("<tên>")`, không tự dựng phòng.

**Independent Test**: dựng một ảnh tĩnh mỗi bối cảnh mới bằng `blender build <phim> S# --still 1`, rồi kiểm bằng `blender check`. Ghép ảnh thành bảng để người dùng xem.

**Acceptance Scenarios**:
1. **Given** một shot gọi `k.set("canteen")`, **When** dựng, **Then** ra căng tin trường Việt: quầy cơm có khay inox, bàn dài ghế băng, quạt trần, cửa sổ nhìn ra sân trường.
2. **Given** `k.set("classroom_vn")`, **Then** ra lớp học Việt: bàn dài 2 chỗ, bảng xanh có bục giảng, quạt trần, cửa sổ chấn song, khẩu hiệu bằng chữ.
3. **Given** bối cảnh `hallway_vn`, `bedroom`, `dental`, `bus`, `park`, `tvstudio`, `village_school`, **Then** mỗi bối cảnh dựng được, có `look` và `cam_dir` trong `k.objects` để đặt máy rộng.
4. **Given** `k.set("office", flag=False)`, **Then** văn phòng không có cờ. Gọi `k.set("office")` như cũ thì văn phòng giữ nguyên như trước.

### Edge Cases
- Phim cũ gọi bối cảnh cũ: không đổi gì (không sửa hình của 7 bối cảnh cũ, chỉ thêm tham số `flag` mặc định `True`).
- Bối cảnh `village_school` (trường làng Tanganyika năm 1962) chỉ vẽ lớp học mái tôn, tường gạch quét vôi, bàn gỗ. Không vẽ người, không vẽ gì chế giễu.

## Requirements

### Functional Requirements
- **FR-001**: Thêm 9 bối cảnh vào `tools/blender/kit/sets/`, mỗi bối cảnh một tệp có hàm `build(k, light="day", seed=…)`:
  - `canteen`
  - `classroom_vn`
  - `hallway_vn`: hành lang có lan can, nhìn ra sân
  - `bedroom`
  - `dental`: phòng khám nha có ghế nha
  - `bus`: bên trong xe đưa đón học sinh
  - `park`: công viên có thảm picnic
  - `tvstudio`: trường quay có khán đài và đèn
  - `village_school`
- **FR-002**: Mỗi bối cảnh dùng đúng vật liệu toon, đường viền và lớp (`fg`, `mid`, `bg`, `far`) như các bối cảnh cũ. Mỗi bối cảnh ghi `k.objects["look"]` và `k.objects["cam_dir"]`. Phòng có chỗ ngồi thì ghi thêm `seats` cho `k.crowd()`.
- **FR-003**: `office.build` có tham số `flag: bool = True`.
- **FR-004**: Trong ảnh rộng, mỗi bối cảnh có ≥ 20 đồ vật (luật `enough_objects` của worldcheck). Không có đồ nổi hay thiếu bóng (luật `float_or_shadow`). Đèn có nguồn nhìn thấy.
- **FR-005**: Chỉ có màu áo vàng của nhân vật chính là vàng đậm (luật của bright-suburb). Bối cảnh không dùng mảng lớn màu `#f2c230`.

### Key Entities
- Bối cảnh: một tệp Python trong `kit/sets/`, dựng phòng, đồ vật, đèn, rồi ghi `k.objects`.

## Success Criteria
- **SC-001**: Cả 9 bối cảnh mới dựng được ảnh tĩnh 1920×1080 trên GPU, không lỗi.
- **SC-002**: `blender check` của ảnh rộng mỗi bối cảnh: 0 lỗi chặn `float_or_shadow`, ≥ 20 đồ vật.
- **SC-003**: Test của bộ dựng Blender (`sh tests/blender/run.sh` hoặc bộ test đang có) vẫn đạt. Bối cảnh cũ không đổi.
- **SC-004**: Người dùng xem bảng ảnh 9 bối cảnh và thấy đúng kiểu Việt. Đây là điểm duyệt bằng mắt; trong giai đoạn thử, người dùng xem cùng video 1 phút.
