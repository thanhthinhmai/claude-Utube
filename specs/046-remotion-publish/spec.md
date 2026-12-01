# Feature Specification: Gói đăng cho phim Remotion

**Feature Branch**: `046-remotion-publish`
**Created**: 2026-12-01
**Status**: Draft
**Mức quy trình**: Nhẹ
**Input**: "Gói đăng cho phim Remotion: (1) thumbnail vẽ được cho phim engine "remotion" (không có index.html): lấy khung từ video master tại thời điểm t của mỗi tiêu đề (kit Remotion không vẽ phụ đề lời đọc), đặt vào trang tạm để thumbs.mjs vẽ chữ và đo chiều cao chữ, độ tương phản như phim trang web; phim trang web không đổi. (2) phụ đề .srt cắt từ lời đọc không còn câu hiện dưới 1 s: câu ngắn (vd "Nothing.", "Swish.") gộp vào câu kề bên cùng dòng lời khi vừa 2 dòng × 42 ký tự và ≤ 7 s; chỉ khi không gộp được mới báo lỗi. Đo trên phim whatif-new-school: publish hết thumb_not_rendered và subtitles_cue."

## Bối cảnh

Phim `whatif-new-school` (Remotion, specs/044) đã qua `qc` tầng 4, nhưng `publish` còn hai lỗi do công cụ:

1. `thumb_not_rendered: the film has no index.html to draw from`. Hiện thumbnail chỉ vẽ được từ trang `index.html` của phim trang web; phim Remotion không có trang này.
2. 8 lỗi `subtitles_cue: … 0.30 s on screen`. Phụ đề cắt từ lời đọc tách theo câu, nên những câu một hai từ như "Nothing.", "Swish.", "Monday." chỉ hiện 0,3–0,9 s, vì câu sau bắt đầu ngay.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Gói đăng đủ cho phim Remotion (Priority: P1)

Người làm phim chạy `sh bin/studio publish <phim Remotion>` và nhận đủ 3 thumbnail (mỗi tiêu đề một ảnh, chữ to trên khung hình của phim) cùng tệp phụ đề đọc được, giống như phim trang web.

**Why this priority**: Không có thumbnail và phụ đề thì gói đăng của phim Remotion không dùng được để đăng; đây là toàn bộ giá trị của tính năng.

**Independent Test**: Chạy `publish whatif-new-school`: có `thumbnail-1..3.png`, `subtitles.srt` không có câu dưới 1 s, và lệnh không báo `thumb_not_rendered` hay `subtitles_cue`.

**Acceptance Scenarios**:

1. **Given** phim Remotion đã render master và có `pack.json` với 3 tiêu đề, **When** chạy `publish`, **Then** mỗi tiêu đề có một thumbnail lấy từ khung của video master tại giây `t` của tiêu đề đó, có chữ của tiêu đề vẽ lên, và các số đo (chiều cao chữ, độ tương phản, phông đã tải) được kiểm như phim trang web.
2. **Given** lời đọc có câu ngắn chỉ kéo dài dưới 1 s trước câu kế tiếp, **When** `publish` cắt phụ đề từ lời đọc, **Then** câu đó được gộp vào câu kề bên trong cùng đoạn lời, nếu phần gộp vừa 2 dòng × 42 ký tự và không quá 7 s.
3. **Given** một câu ngắn không gộp được (đoạn lời chỉ có câu đó, hoặc gộp thì vượt 2 dòng hay 7 s), **When** chạy `publish`, **Then** vẫn báo `subtitles_cue` cho đúng câu đó như hiện nay.
4. **Given** một phim trang web có `index.html`, **When** chạy `publish`, **Then** thumbnail vẫn vẽ từ trang như trước, kết quả không đổi.

### Edge Cases

- Phim Remotion chưa có video master: báo lỗi thiếu `<phim>.mp4` như phim trang web hiện nay.
- Giây `t` của một tiêu đề vượt quá độ dài phim: lấy khung cuối cùng; không làm hỏng các thumbnail khác.
- Máy không có mạng nên không tải được phông của thumbnail: vẽ bằng phông dự phòng, và số đo "phông đã tải" báo sai như luật hiện có.
- Phim Remotion có chữ vẽ sẵn trong hình (thẻ tiêu đề, nhãn): chữ đó là một phần của hình, không ẩn được; người làm phim chọn giây `t` tránh chỗ có chữ.
- Hai câu ngắn liền nhau: gộp lần lượt, tới khi đủ 1 s hoặc không gộp thêm được nữa.
- Phim Remotion chia mỗi nhịp thành nhiều dòng lời ngắn ("Swish." là một dòng riêng), nên ranh giới gộp là đoạn, không phải dòng.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Với phim có `film.json → engine: "remotion"`, `publish` PHẢI vẽ thumbnail từ khung của video master tại giây `t` của mỗi tiêu đề, thay cho trang `index.html`.
- **FR-002**: Thumbnail của phim Remotion PHẢI qua cùng các phép đo và luật như phim trang web: chiều cao chữ, độ tương phản với nền, phông đã tải, kích thước và dung lượng tệp.
- **FR-003**: Phim trang web (có `index.html`) PHẢI giữ nguyên cách vẽ và kết quả thumbnail như hiện nay.
- **FR-004**: Khi cắt phụ đề từ lời đọc, câu hiện dưới 1 s PHẢI được gộp vào câu kề bên trong cùng đoạn lời (cùng `para`; ưu tiên câu sau, rồi câu trước), nếu phần gộp vừa 2 dòng × 42 ký tự và kéo dài không quá 7 s. Nếu câu trước đã đầy, câu cuối của nó được chuyển sang ghép với câu ngắn, thời gian chia theo số từ.
- **FR-005**: Câu không gộp được vẫn PHẢI bị báo `subtitles_cue` như hiện nay. Luật kiểm phụ đề (1–7 s, 2 dòng × 42 ký tự) giữ nguyên.
- **FR-006**: Chữ trong phụ đề sau khi gộp PHẢI giữ đúng lời của kịch bản (`subtitles_text` vẫn đạt).
- **FR-007**: Phụ đề do chính phim cung cấp (đã qua tầng 1) không bị gộp hay sửa.

### Key Entities

- **Thumbnail của tiêu đề**: ảnh `thumbnail-<n>.png` cùng các số đo ghi trong `thumbs.json`. Nguồn hình là trang của phim (phim trang web) hoặc khung của video master (phim Remotion).
- **Câu phụ đề**: khoảng thời gian bắt đầu–kết thúc và 1–2 dòng chữ, cắt từ dòng lời và mốc từ.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: `publish whatif-new-school` ra đủ 3 thumbnail và không còn lỗi `thumb_not_rendered`.
- **SC-002**: `subtitles.srt` của `whatif-new-school` có 0 câu dưới 1 s (trước đó 8 câu), và `subtitles_text` vẫn đạt.
- **SC-003**: Toàn bộ test hiện có của gói đăng và phim trang web vẫn đạt (`tests/filmcheck`, `tests/remotion`, `tests/run.sh`).
- **SC-004**: Có test mới cho cả hai trường hợp: câu ngắn được gộp, và câu ngắn không gộp được vẫn bị báo.

## Assumptions

- Bộ dựng Remotion của xưởng không vẽ phụ đề lời đọc vào hình (`tools/remotion/kit/ui.tsx`: "no captions of the voice"), nên khung của master đã "sạch phụ đề" như luật specs/020 FR-019 yêu cầu.
- Khung lấy từ video master (H.264 chất lượng cao) đủ nét cho thumbnail 1280×720.
- Phông chữ của thumbnail mặc định là phông tiêu đề của bộ dựng (Bricolage Grotesque, nặng 800), hoặc phông ghi trong `pack.json → thumb.font`.
- Không sửa `lib/` (hiến pháp VI) và không sửa bộ dựng `tools/remotion/kit/`.
