# Feature Specification: Luật đa dạng bối cảnh cho phim What If dài

**Feature Branch**: `064-set-variety`
**Created**: 2026-12-08
**Status**: Draft
**Mức quy trình**: Nhẹ
**Input**: "Luật đa dạng bối cảnh cho phim What If dài (Remotion). Đo từ 12 video của bộ mẫu `whatif-long`: mỗi đoạn 146 s có trung vị 16 bối cảnh; bối cảnh dùng nhiều nhất ≤ 21,5 % thời lượng; 3 bối cảnh đầu ≤ 47 %; đổi chỗ trung vị ~4 s, ~2 câu mỗi lần đổi. Kịch bản luôn nêu nơi, lúc hay vật mới, và thời gian trong truyện nhảy. Cần: (1) kế hoạch shot khai báo bối cảnh và kiểu hình của mỗi shot, `qc plan` chặn khi lặp; (2) kiểm kịch bản cảnh báo đoạn có quá ít mốc mới; (3) lệnh đo cùng các số đo này trên bộ mẫu, để ngưỡng lấy từ phong cách chứ không viết cứng. Miễn theo shot chỉ người dùng."

## Bối cảnh

Phim thử phone-battery (2026-12-08, 146 s, 75 shot) xem thấy lặp. Số đo cho thấy vì sao:
- 18 bối cảnh; bối cảnh dùng nhiều nhất (sơ đồ, cùng một nền) chiếm 25 % thời lượng; 3 bối cảnh đầu chiếm 56 %;
- 12 shot sơ đồ cùng một thiết kế; 10 shot điện thoại cận cùng một kiểu.

Bộ mẫu dài (`references/whatif-long`, 12 video, ~12 phút mỗi video) đo theo cửa sổ 146 s:
- trung vị 16 bối cảnh (p25 là 12);
- bối cảnh nhiều nhất chiếm 21,5 %, 3 bối cảnh đầu chiếm 47 %;
- trên cả video: 64 bối cảnh, đổi chỗ trung vị 3,95 s, khoảng 2 câu lời đọc mỗi lần đổi.

Gốc của sự đa dạng nằm ở **kịch bản**: gần như câu nào cũng nêu một nơi, một lúc hay một vật cụ thể mới, thời gian trong truyện nhảy ("Tháng Hai…", "ba năm sau…"), và hình minh hoạ đúng nghĩa đen điều câu nói. Phim phone-battery hỏng từ kịch bản: lời không nêu nơi chốn, nên hình rơi về vài bối cảnh quen.

Người dùng chốt ngày 2026-12-08:
- bối cảnh phải theo lời đọc;
- xây luật trước (spec-kit, mức Nhẹ), rồi viết lại phone-battery theo luật mới.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - `qc plan` chặn phim What If dài lặp bối cảnh (Priority: P1)

Claude lập kế hoạch shot cho một tập What If dài. Mỗi shot ghi bối cảnh (`set`) và kiểu hình (`design`, ví dụ `cu:phone`, `card:bar`, `schematic`). `qc plan` chia phim thành cửa sổ 146 s và chặn cửa sổ nào:
- có bối cảnh dùng nhiều nhất vượt ngưỡng;
- có 3 bối cảnh đầu vượt ngưỡng;
- có một kiểu hình dùng quá số lần cho phép.

Mỗi lỗi ghi cửa sổ, bối cảnh hay kiểu hình bị lặp, các shot liên quan và cách sửa.

**Why this priority**: Đây là chỗ chặn được lỗi người dùng vừa thấy, trước khi tốn công vẽ và dựng.

**Independent Test**: Chạy `qc plan` trên phim phone-battery hiện có, khi đã ghi `set`/`design` cho các shot. Lệnh phải báo lỗi:
- sơ đồ 25 % > 22 %;
- 3 bối cảnh đầu 56 % > 47 %;
- `schematic` và `cu:phone` mỗi kiểu dùng > 3 lần.

Một kế hoạch giả đủ đa dạng thì đạt.

**Acceptance Scenarios**:

1. **Given** một phim What If dài có một bối cảnh chiếm 25 % một cửa sổ, **When** chạy `qc plan`, **Then** lệnh trả mã lỗi, có dòng `set_share`, nêu bối cảnh, phần trăm, ngưỡng và các shot.
2. **Given** 3 bối cảnh đầu chiếm 56 % một cửa sổ, **When** chạy `qc plan`, **Then** có dòng `set_top3`.
3. **Given** một kiểu hình `cu:phone` xuất hiện 10 lần trong một cửa sổ, **When** chạy `qc plan`, **Then** có dòng `design_repeat` nêu kiểu hình, số lần, ngưỡng và các shot.
4. **Given** người dùng đã miễn `design_repeat` cho shot S12, **When** chạy `qc plan`, **Then** S12 không được tính vào số lần lặp, và lời miễn được ghi lại.
5. **Given** một phim What If ngắn (dưới ngưỡng độ dài tối thiểu), **When** chạy `qc plan`, **Then** luật đa dạng bối cảnh không chạy.

---

### User Story 2 - Kiểm kịch bản cảnh báo đoạn thiếu mốc mới (Priority: P2)

Khi viết kịch bản What If dài, mỗi đoạn (nhịp) ghi danh sách mốc `at`: các cụm chữ **có nguyên văn trong lời** nêu một nơi, một lúc hay một vật cụ thể (ví dụ "Seven fifty-nine", "under the next desk"). `script check` tìm từng mốc trong lời để biết nó thuộc câu nào, rồi đếm số mốc mới của từng đoạn (mốc khác mốc đã nêu ngay trước). Mốc không có trong lời là lỗi. Đoạn có ít hơn 1 mốc mới mỗi 2 câu, hoặc có quá 3 câu liền nhau không có mốc, thì bị cảnh báo, kèm các câu đó. Kế hoạch shot lấy bối cảnh từ mốc này, nên bối cảnh theo lời đọc.

**Why this priority**: Gốc của sự đa dạng là kịch bản, nhưng luật P1 đã đủ chặn kết quả xấu. Luật này giúp sửa từ sớm, trước khi tốn credit đọc giọng.

**Independent Test**: Một kịch bản thử có đoạn 6 câu chỉ nêu 1 mốc mới thì bị cảnh báo; đoạn 6 câu có 3 mốc mới thì không.

**Acceptance Scenarios**:

1. **Given** một đoạn 6 câu chỉ có 1 mốc mới, **When** chạy `script check`, **Then** có cảnh báo `script_anchors`, nêu đoạn, số mốc mới, đích và các câu thiếu mốc.
2. **Given** kịch bản What If dài mà không đoạn nào ghi `at`, **When** chạy `script check`, **Then** có một cảnh báo nói cần ghi mốc cho câu (không chặn, để phim cũ vẫn chạy).
3. **Given** kế hoạch shot có shot đổi bối cảnh giữa câu mà câu đó không nêu mốc mới, **When** chạy `qc plan`, **Then** không lỗi: luật chỉ áp lên kịch bản, kế hoạch vẫn được đổi cảnh tự do.

---

### User Story 3 - Ngưỡng đo từ bộ mẫu, ghi vào phong cách (Priority: P3)

`sh bin/studio learn variety <bộ> [--window 146] [--write <phong cách>]` đo trên `shots.json` (nhãn bối cảnh) và `words.json` của mỗi video trong bộ mẫu. Mỗi cửa sổ cho:
- số bối cảnh;
- phần thời lượng của bối cảnh nhiều nhất và của 3 bối cảnh đầu;
- số lần dùng lại nhiều nhất của một bối cảnh;
- thời gian đổi chỗ;
- số câu mỗi lần đổi chỗ.

Lệnh in bảng trung vị và p25/p75. `--write` ghi ngưỡng vào `my-styles/<phong cách>/variety.json`, kèm bằng chứng (bộ, số video, số cửa sổ). `qc plan` dùng ngưỡng của phong cách. Phong cách không có tệp này thì dùng ngưỡng mặc định của What If, đo từ `whatif-long`, ghi trong `tools/remotion/variety.json`.

**Why this priority**: Giữ đúng hiến pháp VIII (học bằng đo): ngưỡng là số đo, không phải cảm nhận. Ngưỡng mặc định đo một lần là đủ cho P1 chạy.

**Independent Test**: Chạy lệnh trên `whatif-long`. Kết quả phải ra trung vị 16 bối cảnh, bối cảnh đầu khoảng 21,5 %, 3 bối cảnh đầu khoảng 47 % (sai không quá 1 điểm phần trăm so với số đo hôm nay).

**Acceptance Scenarios**:

1. **Given** bộ `whatif-long` có nhãn bối cảnh, **When** chạy `learn variety whatif-long`, **Then** lệnh in số đo như trên, theo từng video và gộp lại.
2. **Given** `--write bright-life`, **When** lệnh chạy xong, **Then** `my-styles/bright-life/variety.json` có ngưỡng và bằng chứng; các tệp khác của phong cách giữ nguyên.
3. **Given** một bộ mẫu thiếu nhãn bối cảnh ở một số video, **When** chạy lệnh, **Then** các video đó bị bỏ qua và có ghi lý do; dưới 3 video dùng được thì lệnh trả lỗi.

### Edge Cases

- Phim ngắn hơn cửa sổ nhưng dài hơn độ dài tối thiểu: tính cả phim là một cửa sổ.
- Đoạn cuối ngắn hơn nửa cửa sổ: gộp vào cửa sổ trước.
- Shot không ghi `set`: tính bối cảnh theo giá trị dự phòng hiện có (cỡ cảnh). `qc plan` cảnh báo `set_missing` một lần, liệt kê các shot thiếu.
- Shot không ghi `design`: không tính vào `design_repeat`. Phim What If dài thiếu `design` ở hơn nửa số shot thì cảnh báo.
- Thẻ số liệu (`card:*`): mỗi kiểu thẻ là một kiểu hình riêng, nên năm thẻ cột giống nhau là lặp, còn thẻ cột, thẻ bản đồ, thẻ đồng hồ là ba kiểu khác nhau.
- Hai bối cảnh khác tên mà cùng một nền vẽ: không tự phát hiện. Quy ước là đặt cùng tên `set` (ghi trong hướng dẫn).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Kế hoạch shot của phim What If (Remotion) MUST ghi được `set` và `design` cho mỗi shot, và hai giá trị này MUST đi tới `qc plan`. `set` vẫn rơi về cỡ cảnh như hiện nay khi để trống.
- **FR-002**: `qc plan` MUST chạy luật đa dạng bối cảnh trên phim What If dài, tức phim có từ độ dài tối thiểu trở lên (mặc định 60 s). Phim được chia thành cửa sổ dài theo phong cách (mặc định 146 s).
- **FR-003**: Trong mỗi cửa sổ, `qc plan` MUST chặn:
  - `set_share`: bối cảnh nhiều nhất vượt ngưỡng (mặc định đo từ bộ mẫu: hiện 21 %);
  - `set_top3`: 3 bối cảnh đầu vượt ngưỡng (hiện 47 %);
  - `design_repeat`: một kiểu hình xuất hiện quá số lần (mặc định 3).
- **FR-004**: Mỗi lỗi MUST ghi cửa sổ (giây đầu–cuối), giá trị đo, ngưỡng, các shot liên quan và cách sửa (đổi bối cảnh theo mốc của câu, đổi kiểu thẻ, đổi góc hay vật cận).
- **FR-005**: Lỗi `design_repeat` MUST miễn được theo từng shot bằng `qc except`. `set_share` và `set_top3` MUST miễn được theo từng cửa sổ (theo shot đầu của cửa sổ). Lời miễn MUST ghi lý do. Chỉ người dùng được miễn; Claude không tự miễn.
- **FR-006**: Mỗi đoạn kịch bản What If dài MUST ghi được danh sách mốc `at` (cụm chữ có nguyên văn trong lời). `script check` MUST cảnh báo `script_anchors` khi một đoạn có ít hơn `ceil(số câu / 2)` mốc mới hoặc quá 3 câu liền nhau không có mốc; đích lấy từ phong cách nếu có. Mốc không tìm thấy trong lời là cảnh báo `script_anchor_missing`. Cả hai không chặn.
- **FR-007**: `learn variety <bộ>` MUST đo các số của US3 theo cửa sổ và theo cả video, in trung vị cùng p25/p75. Với `--write`, lệnh MUST ghi `my-styles/<phong cách>/variety.json` gồm ngưỡng (bối cảnh nhiều nhất và 3 bối cảnh đầu lấy trung vị cộng 0,5 điểm, làm tròn; số lần lặp kiểu hình) và bằng chứng.
- **FR-008**: Khi phong cách không có `variety`, `qc plan` MUST dùng ngưỡng mặc định đo từ `whatif-long`, ghi cùng bằng chứng trong `tools/remotion/variety.json`.
- **FR-009**: Không tệp nào ngoài `references/` được ghi tên kênh, tên người hay câu chữ của bộ mẫu (luật bản quyền của hiến pháp).
- **FR-010**: Skill `film-make` (mục What If dài) và `tools/remotion/CLAUDE.md` MUST dạy (không sửa `refs/`, vì đó là tài liệu chép nguyên):
  - viết kịch bản có mốc mới khoảng mỗi 2 câu, với thời gian truyện nhảy;
  - lấy bối cảnh từ mốc của câu;
  - thẻ số liệu mỗi lần một kiểu;
  - ghi `set`/`design` vào kế hoạch.

### Key Entities

- **Bối cảnh của shot (`set`)**: tên nơi chốn hay nền vẽ của shot. Hai shot cùng nền thì cùng tên.
- **Kiểu hình (`design`)**: dạng thiết kế lặp lại được của shot, viết `<loại>:<vật>` (ví dụ `cu:phone`, `card:bar`, `schematic`).
- **Mốc (`at`)**: cụm chữ trong lời nêu nơi, lúc hay vật cụ thể; câu chứa cụm đó là câu có mốc. Mốc mới là mốc khác mốc ngay trước.
- Tên `design` được chọn thay cho `look` vì `look` đã là trường của bước What If nguyên bản (đoạn dựng).
- **Ngưỡng đa dạng (`variety`)**: các ngưỡng cùng bằng chứng (bộ mẫu, số video, số cửa sổ, ngày đo), nằm trong `variety.json` của phong cách (với phim What If: phong cách ở `film.json → template`) hoặc trong mặc định What If.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Trên phim phone-battery hiện tại, `qc plan` báo đủ ba loại lỗi (`set_share`, `set_top3`, `design_repeat`), mỗi lỗi có tên shot và cách sửa.
- **SC-002**: `learn variety whatif-long` cho lại các số đo hôm nay (16 bối cảnh; 21,5 %; 47 %), sai không quá 1 điểm phần trăm, và chạy dưới 10 giây.
- **SC-003**: Phone-battery viết lại theo luật mới đạt `qc plan` mà không cần miễn luật đa dạng. Mỗi cửa sổ có:
  - ít nhất 12 bối cảnh (p25 của bộ mẫu);
  - bối cảnh nhiều nhất ≤ 22 %;
  - 3 bối cảnh đầu ≤ 47 %.
- **SC-004**: Mọi phim What If ngắn và phim không phải What If cho kết quả `qc plan` như trước (cả 5 bộ test đạt).

## Assumptions

- Nhãn bối cảnh của bộ `whatif-long` (`labels.a.place`/`set` trong `profile/vNN/shots.json`) đủ tin để làm ngưỡng, vì đã qua hai lượt gán nhãn ở specs/042.
- Cửa sổ 146 s lấy theo độ dài phim thử phone-battery. Số đo theo cửa sổ của bộ mẫu ít đổi trong khoảng 120–180 s; độ dài cửa sổ là tham số của phong cách.
- Luật chỉ áp cho phim Remotion What If (`method` hoặc `--whatif`). Phim trang web và phim AE không đổi.
- Không cần mô hình AI nào để kiểm mốc: mốc do Claude ghi khi viết kịch bản. Luật chỉ đếm, nên không tốn thêm lượt gọi.
