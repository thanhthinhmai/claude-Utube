# Feature Specification: Nhân vật phẳng và chuyển động tay ngang kênh mẫu

**Feature Branch**: `092-stage-figure-hands` · **Created**: 2026-12-31 · **Status**: Agent duyệt 2026-12-31 (đã sửa theo góp ý); chủ xưởng chấm ở clip thử · **Mức**: Đầy đủ (bộ dựng dùng chung)

**Input**: "Quá xấu tao bảo mày bám giống kênh TOi cơ mà?" · "Bánh cô ba nhân vật vẫn chưa đạt độ đẹp, chuyển động tay" · "Ok làm đi" (chủ xưởng, 2026-12-31)

**Bối cảnh**: phim "tỷ phú làm lao công" dừng ở Design vì nhân vật bị chê. Phim "Bánh cô Ba" từng được agent chấm mù 7,83 so với mẫu 7,93, nhưng chủ xưởng xem thì chưa đạt. Vậy điểm của agent không đủ làm thước đo. Thước đo lần này là **đặt cạnh kênh mẫu, chủ xưởng xem và quyết**.

## Khoảng cách phải lấp
So từng khung liên tiếp của mẫu với phim của xưởng.

| Mặt | Ta | Mẫu |
|---|---|---|
| Số ngón | Ngón cái và bốn ngón mảnh, nhìn xa thành mớ que | Ngón cái và ba ngón mập, nhìn xa vẫn đọc được |
| Mở, nắm tay | Mọi ngón đổi cùng lúc, cùng tốc độ | Mở: ngón cái đi trước, rồi út, giữa, trỏ nối nhau, mỗi ngón gập ở khớp |
| Lật mặt tay | Đổi hẳn ở giữa đường, hình giật | Cổ tay xoay dần |
| Khuỷu | Một ống cong như cao su | Hai ống rời, viền riêng, ống nọ đè ống kia, góc rõ |
| Tay áo | Trơn, cổ tay áo mờ | Bo tay áo là một khối riêng, có nếp gấp |
| Thân theo tay | Chỉ vai nhích chút ít | Vai, đầu, thân cùng đi, rồi giữ dáng mà vẫn sống |
| Tay nghỉ | Buông thẳng, mọi người như nhau | Có dáng: chống hông, đút túi, nắm nhẹ |
| Phân biệt người | Chung một thân, khác màu áo | Khác tóc, kính, mũ, kiểu áo, dáng người |

## User Scenarios & Testing

### US1 - Clip thử đặt cạnh kênh mẫu (P1)
Chủ xưởng nhận một clip 5–8 giây: Nam đang lau sàn sảnh công ty, Khải đi qua làm đổ cà phê rồi chỉ tay sai Nam lau. Clip chạy cạnh một đoạn của kênh mẫu có động tác tay tương đương.

**Vì sao P1**: chưa đạt ở đây thì mọi việc sau vô nghĩa. Clip ngắn nên sửa nhanh và rẻ.

**Test độc lập**: mở một tệp video, thấy hai bên chạy cùng lúc, nói đạt hay chưa.

1. **Given** clip thử, **When** xem từng khung lúc một bàn tay đổi dáng, **Then** lúc mở ngón cái đi trước, lúc nắm ngón cái khép sau cùng, các ngón không đổi cùng lúc, và không khung nào nhảy hình.
2. **Given** Khải chỉ tay, **When** cánh tay đưa lên, **Then** vai, đầu và thân đi theo; dáng cuối giữ lại nhưng vẫn có cử động nhỏ.
3. **Given** Nam cầm cán chổi lau, **When** đẩy và kéo, **Then** hai tay ở đúng chỗ cầm mọi khung và khuỷu gập có góc.
4. **Given** hai người đứng cạnh nhau, **When** bỏ hết màu, **Then** vẫn phân biệt được ai là ai.

### US2 - Mọi phim nhân vật phẳng mới dùng được (P2)
Người viết cảnh mô tả động tác như cũ; phim mới tự được nhân vật và tay kiểu mới. Dáng người, tóc, áo, phụ kiện khai theo từng người.

**Vì sao P2**: chỉ làm sau khi chủ xưởng nói clip thử đạt.

**Test độc lập**: tạo phim mẫu mới và soi bảng nhân vật cùng mọi dáng tay.

1. **Given** phim mới, **When** tạo, **Then** dùng kiểu mới, không phải khai thêm gì.
2. **Given** phim cũ, **When** dựng lại, **Then** hình y như trước và không mất duyệt nào.
3. **Given** phim cũ muốn đổi, **When** chủ xưởng chọn kiểu mới cho phim đó, **Then** xưởng nêu những cảnh phải vẽ lại trước khi làm.

### US3 - Làm tiếp phim "tỷ phú làm lao công" (P3)
Kiểu mới có trong app của chủ xưởng, phim chạy tiếp từ Design với kịch bản và giọng đã duyệt.

**Test độc lập**: mở phim trên app, bảng Design hiện nhân vật kiểu mới.

1. **Given** app đã có kiểu mới, **When** phim chạy tiếp, **Then** không đọc lại giọng, không tốn thêm credit giọng.

### Edge Cases
- Hai lần đổi dáng tay sát nhau: lần sau bắt đầu từ dáng đang dở, không giật về dáng đầu.
- Tay vừa rời đồ vừa đổi dáng: ngón chỉ mở sau khi rời, không xuyên qua đồ.
- Nhân vật nhỏ trong cảnh rộng: ngón vẫn tách rời nhau hoặc gộp thành một khối gọn, không thành đốm mực.
- Nhân vật là trẻ em, quay lưng, ngồi: tay và thân vẫn đúng.
- Lật bàn tay khi cánh tay hướng thẳng về phía người xem.
- Không có GPU: dừng và báo, không dựng bằng CPU.

## Requirements

### Functional Requirements
- **FR-001**: Mỗi ngón PHẢI cử động riêng và gập ở khớp; khi mở, ngón cái đi trước rồi các ngón nối nhau; khi nắm, các ngón khép trước, ngón cái đè lên sau cùng. Đổi dáng giữa chừng thì đi tiếp từ dáng đang dở.
- **FR-002**: Bàn tay đổi mặt PHẢI đi qua dáng trung gian; cổ tay xoay theo cẳng tay.
- **FR-003**: Cánh tay PHẢI là hai khối có khuỷu rõ góc, bo tay áo là khối riêng, có nếp gấp khi gập.
- **FR-004**: Khi tay đưa đi, vai, đầu và thân PHẢI đi theo, lệch nhịp nhau, rồi giữ dáng sống. Cảnh vẫn được phép tắt phần tự động này.
- **FR-005**: Tay không làm gì PHẢI có dáng nghỉ; có ít nhất bốn dáng để chọn.
- **FR-006**: Mỗi nhân vật PHẢI khai được dáng người, kiểu tóc, kiểu áo, phụ kiện, nét mặt mặc định; hai người trong một phim không được chỉ khác nhau ở màu.
- **FR-007**: Hình PHẢI theo số đo đã học của kênh mẫu: viền theo cỡ đầu, đầu tròn, mí nặng, vệt bóng ở góc trên trái, người lớn cao 2,9 đầu.
- **FR-008**: KHÔNG chép nhân vật, câu chuyện, lời, nhạc hay giọng của kênh mẫu. Không đưa tên hay khung hình của kênh vào phim. Clip so sánh chỉ xem nội bộ, không vào kho mã.
- **FR-009**: Phim cũ PHẢI giữ nguyên hình, mã theo dõi và các duyệt.
- **FR-010**: Clip thử và ghi chú của chủ xưởng là cửa: US2 không bắt đầu khi chưa có lời "đạt".
- **FR-011**: Các phép soi đang có (tay chạm đồ, khuỷu, nhảy hình, chân trượt…) PHẢI chạy trên kiểu mới; thêm phép soi ngón đổi cùng lúc và ngón nhảy hình.
- **FR-012**: Mọi hình do code sinh ra, dựng trên GPU.
- **FR-013**: Tài liệu của xưởng và bài hướng dẫn PHẢI cập nhật theo.

### Key Entities
- **Kiểu nhân vật**: phiên bản của bộ vẽ mà một phim dùng; phim cũ giữ kiểu cũ.
- **Dáng tay**: vị trí khớp của từng ngón, mặt bàn tay và hướng cổ tay.
- **Hồ sơ nhân vật**: dáng người, tóc, áo, phụ kiện, nét mặt mặc định.

## Success Criteria
- **SC-001**: Chủ xưởng xem clip thử cạnh kênh mẫu và nói đạt, trong tối đa 3 vòng sửa. Hết 3 vòng chưa đạt thì dừng, nêu mặt còn thiếu và cách khác.
- **SC-002**: Trong clip thử, lúc mở ngón cái bắt đầu trước ngón cuối ít nhất 2 khung (lúc nắm thì ngược lại) và cả động tác nằm trong 6–14 khung (25 khung mỗi giây).
- **SC-003**: Không đầu ngón nào đi quá 12 % bề ngang đầu giữa hai khung liền nhau, tính so với cổ tay; không có khung nào đổi mặt tay mà không qua dáng trung gian.
- **SC-004**: Trong ảnh hình bóng một màu của các nhân vật clip thử, một agent chưa xem phim ghép đúng 100 % tên với bảng nhân vật.
- **SC-005**: Dữ liệu vẽ của phim "Bánh cô Ba" và phim mẫu cũ giống hệt trước từng byte.
- **SC-006**: Các bộ test liên quan đạt; thời gian vẽ mỗi khung không tăng quá 15 %.

## Assumptions
- Kênh mẫu là chuẩn về cách vẽ và cử động; nhân vật là của xưởng.
- Bối cảnh trong clip thử theo số đo ánh sáng đã học, vì chủ xưởng chấm cả khung hình. Bộ bối cảnh dùng chung không thuộc spec này.
- Clip thử không cần giọng hay nhạc.
- Không tốn credit ở US1, US2.
- Đưa bản mới vào app và phát hành bộ cài cần chủ xưởng đồng ý riêng.

## Ngoài phạm vi
- Nhân vật 3D, phim After Effects, phim Remotion không có cảnh sân khấu.
- Vẽ lại "Bánh cô Ba".
- Lưu bộ đã học của kênh mẫu thành phong cách dùng chung.
