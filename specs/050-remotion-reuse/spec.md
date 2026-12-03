# Feature Specification: Phim Remotion không dựng lại thứ không đổi

**Feature Branch**: `050-remotion-reuse`
**Created**: 2026-12-03
**Status**: Draft
**Mức quy trình**: Đầy đủ
**Input**: "Sửa công cụ cho phim Remotion theo số đo của whatif-ngu-ho: (1) master dùng lại bản nháp khi code các shot không đổi, (2) giữ tiếng đã dựng khi đầu vào tiếng không đổi, (3) lưới chuyển động đọc video một lượt, (4) qc shots chỉ đo lại các shot đã đổi. Giữ nguyên chất lượng."

## Bối cảnh

Phim `whatif-ngu-ho` dài 9 phút 12 giây, có 240 shot. Phim làm mất 5,2 giờ. Đo từng bước thì phần lớn thời gian là dựng lại những thứ không đổi:

| Việc | Đo được | Vì sao lặp lại |
|---|---|---|
| Lệnh `remotion render` (master) sau bản nháp | ~29 phút vẽ lại cả 49 phần | Bộ nhớ đệm khoá theo cả phim, và các phần bị xoá sau mỗi lần dựng. Không shot nào đổi mà vẫn vẽ lại hết |
| Mỗi lệnh `remotion fix` | ~40 s vẽ shot + **8,6 phút** dựng lại tiếng của cả phim + ~1 phút ghép | Tiếng được dựng lại ở mọi lần render và fix, dù tiếng không đổi |
| Lưới chuyển động (motiongrid) | ước ~2 giờ cho cả phim | Mỗi khung giải mã video lại từ khung 0 |
| `qc shots` sau mỗi fix | 5–7 phút, chạy 7 lần | Lần nào cũng đo lại cả 240 shot, dù fix chỉ đổi 1–2 shot |

Trong 5,2 giờ có 4 lượt fix (83 phút) và 7 lần qc shots. Quy trình gom lỗi đã được ghi lại để làm theo, nên các lượt fix ít đi. Nhưng chi phí cố định của mỗi lượt vẫn do công cụ gây ra.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Master không vẽ lại bản nháp (Priority: P1)

Người làm phim đã có bản nháp: video thô đã dựng, đã kiểm, đã sửa. Họ chạy lệnh dựng master. Shot nào có code, độ dài và bộ dựng chung không đổi so với video thô hiện có thì được dùng lại nguyên khung. Chỉ những shot đã đổi mới được vẽ. Nếu không có shot nào đổi, lệnh đi thẳng sang bước master (trộn tiếng, đo độ lớn, xuất bản cuối).

**Why this priority**: Đây là khoản lớn nhất, khoảng 29 phút cho mỗi phim 9 phút. Không đổi gì mà vẫn tốn thời gian.

**Independent Test**: Dựng nháp một phim mẫu, rồi chạy lệnh dựng master ngay. Lệnh báo 0 shot cần vẽ. Từng khung của video thô giữ nguyên.

**Acceptance Scenarios**:

1. **Given** video thô khớp code hiện tại, **When** chạy lệnh dựng (không có `--fresh`), **Then** không vẽ khung nào, lệnh báo "dùng lại video thô" và đi tiếp sang master.
2. **Given** 3 shot đã đổi code từ lần dựng trước và độ dài các shot không đổi, **When** chạy lệnh dựng, **Then** chỉ vẽ 3 shot đó rồi ghép theo khung. Kết quả giống như chạy `remotion fix` cho 3 shot đó.
3. **Given** độ dài shot đã đổi, hoặc bộ dựng chung đã đổi, hoặc tỉ lệ dựng khác, **When** chạy lệnh dựng, **Then** vẽ lại toàn phim như hiện nay và báo lý do.
4. **Given** người làm phim truyền `--fresh`, **When** chạy lệnh dựng, **Then** vẽ lại toàn phim, không dùng lại gì.
5. **Given** video thô hiện có được dựng bằng phần mềm (không phải GPU), **When** chạy lệnh dựng, **Then** không dùng lại video đó.

---

### User Story 2 - Không dựng lại tiếng khi tiếng không đổi (Priority: P2)

Mỗi lần render hoặc fix, phần tiếng của phim chỉ được dựng lại khi có thứ có thể làm đổi tiếng thay đổi: lời đọc, nhạc, tiếng động, thời điểm của chúng, độ dài phim, hoặc phần mã dựng tiếng. Nếu không đổi, dùng lại phần tiếng đã dựng lần trước.

**Why this priority**: Đây là 8,6 trong ~10 phút của mỗi lượt fix. Nó là phần lớn nhất trong chi phí cố định của mỗi lượt sửa, và nút "Fix with Claude" trên app cũng được lợi.

**Independent Test**: Fix 1 shot hai lần liên tiếp, chỉ đổi hình. Lần đầu dựng tiếng, lần sau báo "dùng lại tiếng". Tiếng trong hai video ra giống hệt nhau, từng mẫu.

**Acceptance Scenarios**:

1. **Given** lần dựng trước đã có tiếng và từ đó chỉ code hình của shot đổi, **When** chạy fix, **Then** tiếng được dùng lại, không dựng lại.
2. **Given** một tiếng động, lời đọc, nhạc, mức âm hay thời điểm trong tệp tập phim đổi, **When** chạy fix hoặc render, **Then** tiếng được dựng lại.
3. **Given** một tệp âm thanh mà phim dùng có nội dung thay đổi nhưng giữ nguyên tên, **When** chạy fix, **Then** tiếng được dựng lại.
4. **Given** phần tiếng đã lưu bị thiếu hoặc hỏng (độ dài khác độ dài phim), **When** chạy fix, **Then** tiếng được dựng lại, không lỗi.

---

### User Story 3 - Lưới chuyển động nhanh cho cả phim (Priority: P3)

Người làm phim (hoặc Claude khi tự kiểm) xin lưới chuyển động cho một số shot hay cho cả phim. Video chỉ được đọc một lượt, nên cả phim 9 phút xong trong vài phút chứ không phải hai giờ.

**Why this priority**: Kiểm chuyển động (đi tại chỗ, rơi, bắt) là bước bắt buộc trên bản nháp. Hiện chỉ dám chạy cho vài shot hành động, vì chạy cả phim quá lâu.

**Independent Test**: Tạo lưới cho 10 shot bằng cách cũ và cách mới. Hai bộ ảnh có cùng số khung, cùng nhãn, cùng vị trí. Cách mới nhanh hơn ít nhất 10 lần.

**Acceptance Scenarios**:

1. **Given** một video thô và danh sách shot, **When** tạo lưới, **Then** mỗi shot có một tờ, cùng bố cục và nhãn số khung như hiện nay.
2. **Given** một khoảng khung (`--range`), **When** tạo lưới, **Then** kết quả như hiện nay.

---

### User Story 4 - qc shots chỉ đo lại shot đã đổi (Priority: P4)

Sau một fix, `qc shots` chỉ vẽ và đo lại các shot đã đổi kể từ lần qc trước, cùng hai shot kề bên mỗi shot đó (vì luật cắt so sánh hai shot cạnh nhau). Số đo của các shot khác lấy lại từ lần trước. Kết quả vẫn là một kết quả qc cho cả phim, ứng với phim hiện tại.

**Why this priority**: Mỗi lần tiết kiệm 4–6 phút. Nhưng vì ảnh hưởng tới cổng chặn chất lượng, nó phải bằng chứng là bằng một lần qc đầy đủ. Vì thế làm sau cùng.

**Independent Test**: Trên phim mẫu, đổi 2 shot, rồi chạy qc tăng dần và qc đầy đủ. Hai danh sách lỗi giống nhau (cùng shot, cùng luật, cùng mức).

**Acceptance Scenarios**:

1. **Given** lần qc shots trước đạt và chỉ code của 2 shot đổi, **When** chạy qc shots, **Then** chỉ vẽ khung của 2 shot đó và các shot kề bên. Lệnh báo số shot đã đo lại, và kết quả ghi cho phim hiện tại.
2. **Given** độ dài shot, lời đọc, phong cách hay bộ dựng chung đổi, hoặc lần qc trước được đo ở chế độ khác (ảnh tĩnh hay khung video), **When** chạy qc shots, **Then** đo lại cả phim như hiện nay.
3. **Given** người làm phim muốn đo lại toàn bộ, **When** chạy qc shots kèm cờ đo đầy đủ, **Then** đo lại cả phim.

---

### Edge Cases

- Dựng bị ngắt giữa chừng: video thô cũ và hồ sơ dựng vẫn đúng như trước khi chạy. Lần chạy sau không dùng lại thứ dở dang.
- Hồ sơ dựng không có mã từng shot (phim dựng trước tính năng này): coi như mọi shot đã đổi, vẽ lại toàn phim.
- Shot bị đổi tên, thêm hoặc bớt: độ dài các shot đổi, nên vẽ lại toàn phim.
- Một tệp chung của phim mà mọi shot dùng (thành phần dùng chung của phim, tệp tập phim) đổi nhưng code từng shot không đổi: phải vẽ lại toàn phim, vì không biết shot nào bị ảnh hưởng. Riêng phần chỉ đổi tiếng thì không cần vẽ lại hình.
- Video master do app đang giữ bằng liên kết cứng: không ghi đè lên bản đã giao. Luật hiện có (bỏ liên kết trước khi ghi) được giữ.
- Tiếng có tiếng Sonniss: việc dùng lại tiếng không đưa âm thanh vào mô hình nào. Chỉ so mã băm của tệp.

## Requirements *(mandatory)*

### Functional Requirements

**Dùng lại hình (US1)**
- **FR-001**: Lệnh dựng toàn phim PHẢI dùng lại video thô hiện có khi cả 5 điều kiện cùng đúng:
  - bộ dựng chung giống nhau;
  - danh sách và độ dài shot giống nhau;
  - tỉ lệ dựng giống nhau;
  - video thô có đúng số khung của phim;
  - lần dựng trước dùng GPU.
- **FR-002**: Khi FR-001 đúng và có shot đổi code, lệnh PHẢI chỉ vẽ các shot đó, ghép theo khung vào video thô, rồi kiểm số khung như một lần fix.
- **FR-003**: Khi có tệp chung của phim (không phải code của riêng một shot, và không phải phần chỉ dành cho tiếng) đổi, lệnh PHẢI vẽ lại toàn phim.
- **FR-004**: Mỗi lần dựng PHẢI báo và ghi vào hồ sơ dựng: số shot dùng lại, số shot vẽ mới, lý do nếu vẽ lại toàn phim.
- **FR-005**: Cờ `--fresh` PHẢI luôn vẽ lại toàn phim.

**Dùng lại tiếng (US2)**
- **FR-006**: Render và fix PHẢI dùng lại phần tiếng đã dựng khi dấu vân tay của mọi đầu vào tiếng giống lần trước. Đầu vào tiếng gồm:
  - nội dung các tệp âm thanh mà phim dùng;
  - các mục tiếng và mức âm trong tệp tập phim;
  - dòng thời gian;
  - độ dài phim;
  - phần mã dựng tiếng của bộ dựng chung.
- **FR-007**: Đầu vào nào không đọc được để lấy dấu vân tay thì PHẢI dựng lại tiếng. Khi không chắc, luôn dựng lại.
- **FR-008**: Phần tiếng dùng lại PHẢI được kiểm độ dài khớp với phim trước khi ghép. Không khớp thì dựng lại.

**Lưới chuyển động (US3)**
- **FR-009**: Công cụ lưới chuyển động PHẢI cho ra cùng tờ ảnh (cùng khung, nhãn, bố cục) như hiện nay. Mỗi lần chạy chỉ đọc video một lượt.

**qc shots tăng dần (US4)**
- **FR-010**: qc shots PHẢI chỉ vẽ lại các shot đã đổi code kể từ lần qc trước, cùng shot liền trước và liền sau mỗi shot đó, khi 3 điều kiện cùng đúng:
  - độ dài shot, lời đọc, phong cách, bộ dựng chung và chế độ vẽ giống lần trước;
  - lần trước có lưu số đo từng khung;
  - không có cờ đo đầy đủ.
- **FR-011**: Kết quả qc tăng dần PHẢI là một kết quả cho cả phim, có dấu vân tay của phim hiện tại. Các luật áp trên toàn phim (nhịp, ngữ pháp cắt, phân bố cỡ cảnh) PHẢI chạy lại trên số đo gộp.
- **FR-012**: Luật duyệt điểm Shots không đổi: phim đổi sau khi duyệt thì vẫn phải duyệt lại.

**Chung**
- **FR-013**: Nút "Fix with Claude" và lệnh `remotion fix` của app PHẢI được lợi từ FR-006 mà không cần đổi gì ở app.
- **FR-014**: Phim trang web, phim AE và phim Blender không đổi hành vi.

### Key Entities

- **Hồ sơ dựng**: những gì video thô hiện có được dựng từ đó: mã bộ dựng, mã từng shot, độ dài shot, tỉ lệ, bộ máy dựng, dấu vân tay tiếng, và số shot dùng lại hay vẽ mới.
- **Tiếng đã lưu**: phần tiếng của lần dựng trước, kèm dấu vân tay đầu vào tiếng.
- **Số đo qc theo shot**: số đo từng khung của lần qc trước, kèm dấu vân tay của từng shot.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Phim 9 phút, 240 shot, không shot nào đổi từ bản nháp: bước vẽ của lệnh dựng master ≤ 1 phút (trước đây ~29 phút). Mọi khung của video thô giống hệt bản nháp (so mã băm từng khung).
- **SC-002**: Lệnh dựng khi có k shot đổi mất không quá thời gian của `remotion fix` cho k shot đó, cộng 1 phút.
- **SC-003**: Fix 2 shot trên phim 9 phút khi tiếng không đổi: ≤ 3 phút từ đầu đến cuối (trước đây ~10,5 phút). Tiếng ra giống hệt từng mẫu với tiếng dựng mới.
- **SC-004**: Lưới chuyển động cho cả phim 9 phút ≤ 10 phút (ước tính cũ ~2 giờ). Lưới cho 10 shot nhanh hơn cách cũ ít nhất 10 lần, và ảnh có cùng khung, cùng nhãn.
- **SC-005**: qc shots sau một fix 2 shot ≤ 1,5 phút (trước đây 5–7 phút). Danh sách lỗi giống một lần qc đầy đủ trên ít nhất 3 bộ đổi thử (đổi đầu phim, giữa phim, cuối phim).
- **SC-006**: Làm lại `whatif-ngu-ho` theo quy trình gom lỗi, với 1 lượt fix, ước tổng ≤ 3 giờ (trước đây 5,2 giờ, quy trình gom lỗi không sửa công cụ ~3,9 giờ). Ước bằng thời gian đo từng bước, không làm lại phim.
- **SC-007**: Mọi bộ test hiện có vẫn đạt.

## Assumptions

- Người làm phim chạy lệnh dựng master không có `--fresh` sau bản nháp. Tài liệu (skill film-make, `tools/remotion/CLAUDE.md`) sẽ nói rõ khi nào nên dùng `--fresh`.
- Mã băm từng shot hiện có (code từ `export const S…` tới shot sau) đủ để biết shot đổi. Code ngoài các shot (thành phần dùng chung của phim) được coi là tệp chung (FR-003).
- Chỉ dùng lại khi chắc. Mọi trường hợp không chắc đều dựng lại như hiện nay, nên chất lượng không giảm.
- Phần duyệt Shots theo từng shot nằm ngoài phạm vi (FR-012). Người dùng vẫn duyệt lại cả điểm Shots sau mỗi thay đổi.
- Không đổi bộ máy dựng, bản Remotion hay app desktop.
