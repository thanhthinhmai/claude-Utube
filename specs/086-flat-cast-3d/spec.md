# Feature Specification: Phim nhân vật phẳng đứng trong bối cảnh 3D, ngang kênh mẫu

**Feature Branch**: `086-flat-cast-3d` · **Created**: 2026-12-26 · **Status**: Chủ xưởng duyệt 2026-12-26 · **Mức**: Đầy đủ

**Input**: "Nâng cấp sao cho đạt được như mẫu cho tao" (chủ xưởng, 2026-12-26, sau khi xem kết quả chấm vòng 3)

**Bối cảnh**: ba vòng thử ngoài xưởng cho thấy cách làm này ra được phim, nhưng agent ngoài chấm 6,4–6,8 trong khi kênh mẫu (TOI-Histoire) được 8,5. Lỗi còn lại phần lớn do máy không biết ai đang cầm gì, tay nào ở trước, ai ở đâu qua từng cảnh. Vá tay thì phim sau lại gặp.

## Khoảng cách phải lấp
Điểm vòng 3, cao nhất trong ba đoạn thử so với mẫu.

| Mặt | Ta | Mẫu | Lấp bằng |
|---|---|---|---|
| Kịch bản | 7,5 | 9 | Xem trọn 3 video mẫu (mới xem 14–19 %, chưa xem đoạn kết nào), rút công thức mở, chuỗi tình huống, câu chốt (US5) |
| Dàn cảnh | 7 | 8,5 | Luật khung hình và lớp tiền cảnh (US3) |
| Diễn xuất | 7 | 8 | Đầu xoay ba phần tư, người nghe biết phản ứng (US4) |
| Chuyển động | 7 | 8 | Bộ động tác có khung trung gian, không nhảy dáng (US4) |
| Tay, chạm đồ, che nhau | 7 (thấp nhất 4,5) | 8 | Tay gắn vào đồ, người chạm nhau vẽ chung (US1) |
| Máy quay | 6 | 8,5 | Đi vào chiều sâu, qua vai, góc cao và thấp (US3) |
| Ánh sáng | 8 | 8,5 | Đạt mức cho phép; giữ, nhân vật ăn theo màu đèn |
| Bối cảnh | 7,5 | 9 | Nhiều nơi hơn, đủ chi tiết, đổi nơi đúng nhịp (US3) |
| Cắt và nối cảnh | 7 | 8,5 | Sổ cảnh và phép kiểm qua chỗ cắt (US2) |
| Lời thoại | 7 | 8 | Hai người nói qua lại (US4) |

## Quyết định cần chủ xưởng
| # | Câu hỏi | Đề xuất |
|---|---|---|
| A | Sửa hiến pháp VII (4.6.0) cho phim Remotion có **cảnh dựng hẳn bằng Blender**, nhân vật vẫn vẽ phẳng bằng code của phim? | Có. Không sửa thì không làm được trong xưởng |
| B | Thế nào là "như mẫu"? | Ba agent chấm mù (không biết đoạn nào của ai): điểm tổng kém mẫu không quá 0,5, không mặt nào kém quá 1,0, không lỗi nặng. Sau đó **chủ xưởng xem có tiếng và là người quyết cuối** |
| C | Chứng minh chất lượng bằng gì? | **Trước**: một đoạn mới 20–30 giây làm ngoài xưởng, chấm mù. Đạt mới xây công cụ. **Sau**: phim nghiệm thu 75–90 giây, khoảng 10 nơi hoặc góc riêng của một nơi, có hai người nói qua lại, làm trọn bằng công cụ |
| D | Giọng đọc? | Giọng máy miễn phí tới khi hình đạt. Muốn dùng ElevenLabs thì hỏi riêng, nêu số credit |
| E | Làm mãi chưa đạt thì sao? | Tối đa 3 vòng chấm cho đoạn thử, 3 vòng cho phim nghiệm thu. Hết vòng chưa đạt thì dừng, báo điểm thật và mặt còn thiếu. Đoạn thử không đạt thì chưa tốn công xây công cụ |

## User Scenarios & Testing

### US1 - Tay cầm đúng đồ, người chạm nhau đúng lớp (P1)
Người viết cảnh chỉ nói "người này cầm quai này", "bà ôm cậu". Xưởng tự đặt tay, tự biết phần nào che phần nào.

**Vì sao P1**: mặt thấp điểm nhất (4,5) và là lỗi duy nhất bị xếp loại nặng.

**Test độc lập**: dựng lại cái ôm, cảnh đưa cốc, cảnh bê thùng nhìn từ trước và cảnh vào bếp.

1. **Given** hai người ôm nhau, **When** dựng, **Then** không tay nào bị cắt bằng đường thẳng; thứ tự che đúng như khai.
2. **Given** một người cầm đồ, **When** người, đồ hoặc máy di chuyển, **Then** tay ở đúng chỗ cầm ở mọi khung.
3. **Given** đồ được đưa từ người này sang người kia, **When** dựng, **Then** có lúc cả hai cùng chạm, và đồ không nhảy lớp.
   Lúc hai người vừa chạm và vừa rời nhau cũng không được giật hình hay đổi bóng.
4. **Given** đồ rời mặt đất mà không ai cầm, **When** kiểm, **Then** xưởng báo lỗi trước khi dựng.

### US2 - Chuyện liền mạch qua mọi chỗ cắt (P1)
Mỗi cảnh ghi nơi, giờ trong ngày, ai có mặt, ai cầm gì, đồ vật đang thế nào, đi hướng nào. Xưởng đối chiếu cảnh trước với cảnh sau.

**Vì sao P1**: bộ kiểm hiện tại báo 0 lỗi trong khi có 10 lỗi nối cảnh và chạm đồ; lỗi ngày/đêm chỉ thấy khi xem bằng mắt.

**Test độc lập**: đưa lại nguyên các lỗi đã gặp vào một phim thử, đếm số lỗi máy bắt được.

1. **Given** cảnh trước đang bê thùng, **When** cảnh sau cùng lúc đó lại buông tay, **Then** báo lỗi, nêu hai cảnh.
2. **Given** ngoài phố ban ngày, **When** bước vào nhà đã là đêm mà không khai thời gian trôi, **Then** báo lỗi.
3. **Given** một người ở hai nơi cùng lúc, đường đi quay ngược, đồ biến mất hay vũng nước tự có, **Then** báo lỗi.
4. **Given** kịch bản cố ý nhảy thời gian, **When** đã khai, **Then** không báo.

### US3 - Máy quay, khung hình và bối cảnh như mẫu (P1)
Phim có máy đi vào chiều sâu, góc qua vai, góc cao, góc thấp, người hoặc đồ ở tiền cảnh, và đổi nơi đủ nhanh.

**Vì sao P1**: máy quay kém mẫu nhiều nhất (2,5 điểm).

**Test độc lập**: đo phân bố cỡ cảnh, góc máy, nhịp cắt và nhịp đổi nơi của phim nghiệm thu so với số đo mẫu.

1. **Given** máy đi vào giữa hai người, **When** dựng, **Then** gần xa trượt khác nhau đúng phối cảnh, nhân vật không lộ là tấm phẳng.
2. **Given** góc qua vai, **When** dựng, **Then** vai và đầu người trước to, mờ vừa phải, không che mặt người nói.
3. **Given** nhân vật chính xuất hiện lần đầu, **When** kiểm, **Then** mặt phải nằm trọn trong khung.

### US4 - Nhân vật diễn và nói chuyện (P2)
Đầu xoay được ba phần tư, động tác có khung trung gian, người nói mấp máy đúng lời, người nghe nhìn và phản ứng.

**Test độc lập**: một đoạn đối thoại 15 giây hai người, có xoay người, ngồi xuống và một phản ứng câm.

1. **Given** nhân vật xoay, ngồi hoặc đổi dáng, **When** dựng, **Then** không có khung nào tay, đầu hay thân nhảy cóc.
2. **Given** hai người nói qua lại, **When** dựng, **Then** đúng người mở miệng, người kia nhìn về người nói và có ít nhất một phản ứng.
3. **Given** đứng yên trong nhà, **Then** khăn, áo rũ xuống, không bay ngang.

### US5 - Kịch bản theo công thức của mẫu (P2)
Trước khi viết, xưởng học trọn các video mẫu và có bảng công thức kèm mốc giây làm bằng chứng.

**Test độc lập**: chấm kịch bản phim nghiệm thu theo bảng công thức trước khi dựng.

1. **Given** kịch bản, **When** chấm, **Then** mỗi câu có một hình cho thấy đúng điều đang nói, cứ 10–12 giây có một biến cố mới, và câu chốt nhìn là hiểu.
2. **Given** công thức học được, **Then** chỉ dùng cách kể; chuyện, nhân vật, lời là của mình.

### US6 - Làm và duyệt trong quy trình của xưởng (P2)
Phim kiểu này đi qua các bước duyệt đang có trên app. Sửa một cảnh chỉ dựng lại cảnh đó.

**Test độc lập**: đưa phim nghiệm thu qua app từ Design đến Master, ghim một ghi chú, sửa một cảnh.

1. **Given** một cảnh đổi, **When** sửa, **Then** chỉ cảnh đó dựng lại, cảnh khác giữ nguyên từng khung và giữ duyệt.
2. **Given** phim cũ hoặc phim không dùng cách này, **Then** hình, mã theo dõi và duyệt y như trước.

### Edge Cases
- Tay không với tới chỗ cầm: dừng, nêu cảnh, người, thiếu bao nhiêu; không kéo dài tay.
- Hai tấm nhân vật đi xuyên qua nhau: dừng trước khi dựng, nêu khung.
- Máy tới quá sát hoặc quay lệch làm lộ tấm phẳng: dừng và nêu giới hạn.
- Đồ không vẽ được trong tay (quá to, quá nhỏ): đồ to là đồ 3D, đồ cầm tay nhỏ vẽ phẳng cùng nhân vật.
- Không có GPU cho Blender hoặc fframes: dừng và báo, không dựng bằng CPU.
- Máy tắt giữa lúc dựng: chạy lại thì tiếp từ cảnh dở.
- Giọng thu lại làm cảnh dài ra: nêu cảnh nào phải dựng lại.
- Sửa code cảnh mà quên dựng lại: dừng trước khi ra video, không dùng hình cũ.
- Ổ đĩa sắp đầy: dừng trước khi dựng, nêu cần bao nhiêu.
- Đang ở trong việc của app (chưa có cầu nối Blender): dừng, nói phải dựng từ chat, như ảnh nền ở 085.

## Requirements

### Functional Requirements
- **FR-001**: Phim Remotion PHẢI có được cảnh mà nhân vật vẽ phẳng đứng thật trong không gian Blender: có bóng đổ, che và bị che đúng, ăn theo màu đèn.
- **FR-002**: Người viết PHẢI khai được ai cầm đồ gì ở chỗ nào; tay tự bám ở mọi khung.
- **FR-003**: Hai người chạm nhau PHẢI được vẽ thành một nhóm có thứ tự lớp khai rõ từng tay, từng người, từng đồ.
- **FR-004**: Mỗi cảnh PHẢI có trạng thái đầu và cuối trong sổ cảnh: nơi, thời điểm, người, đồ cầm, trạng thái đồ, hướng đi.
- **FR-005**: Trước khi dựng, xưởng PHẢI kiểm: tay chạm đồ, đồ lơ lửng, lớp che nhau, tấm xuyên nhau, nhảy dáng, chân trượt, mặt bị cắt hay bị che, và nối cảnh theo sổ. Có lỗi thì dừng. Chỉ chủ xưởng được miễn, theo từng cảnh.
- **FR-006**: Máy quay PHẢI làm được: đứng yên, đẩy vào chiều sâu, đi ngang theo người, qua vai, cao, thấp, nhìn xuống, lấy nét gần/xa.
- **FR-007**: Xưởng PHẢI đo phim so với mẫu về cỡ cảnh, góc máy, nhịp cắt, nhịp đổi nơi và nêu chỗ lệch.
- **FR-008**: Nhân vật PHẢI có dáng trước, ba phần tư, nghiêng, sau; có động tác đi, chạy, xoay, ngồi, bê, kéo, đưa đồ, ôm, chỉ, giật mình, nói, nghe.
- **FR-009**: Lời thoại nhiều người PHẢI gắn đúng người nói; miệng theo giờ từng chữ.
- **FR-010**: Công thức kịch bản PHẢI rút từ việc xem trọn các video mẫu, mỗi kết luận có mốc giây.
- **FR-011**: Mọi bước duyệt (Design, Animatic, Camera, Actions, Board, Video) PHẢI hiện đúng cảnh đã dựng.
- **FR-012**: Sửa một cảnh PHẢI chỉ dựng lại cảnh đó, giữ một bản trước.
- **FR-013**: Dàn nhân vật dùng dàn của demo mới (mặt tròn trắng), KHÔNG dùng dàn đầu đen và KHÔNG chép nhân vật của kênh mẫu.
- **FR-014**: Phim không dùng cách này PHẢI giữ nguyên hình, mã theo dõi và các duyệt.
- **FR-015**: Mọi hình PHẢI do code sinh ra; không dùng AI tạo ảnh. Mọi lượt dựng PHẢI chạy trên GPU.
- **FR-016**: Hiến pháp VII, `CLAUDE.md`, skill làm phim, bài hướng dẫn PHẢI cập nhật theo.

### Key Entities
- **Cảnh 3D**: một cảnh phim gồm nơi, máy quay, nhân vật, đồ vật theo thời gian.
- **Sổ cảnh**: trạng thái đầu và cuối của mọi cảnh, dùng để đối chiếu qua chỗ cắt.
- **Tấm nhân vật**: hình vẽ phẳng của một người, gồm nhiều lớp (tay sau, thân, tay trước).
- **Nhóm chạm nhau**: hai người và đồ giữa họ, vẽ chung một tấm trong lúc chạm.
- **Chỗ cầm**: điểm trên đồ vật mà tay bám vào.
- **Bảng công thức**: cách kể của kênh mẫu, kèm mốc giây.

## Success Criteria
- **SC-001**: Trung bình ba lượt chấm mù độc lập, điểm tổng kém mẫu ≤ 0,5; không mặt nào kém quá 1,0; không lỗi loại nặng. Áp cho **đoạn thử 20–30 giây** (trước khi xây công cụ) và cho **phim nghiệm thu** (cuối).
- **SC-002**: Chủ xưởng xem đoạn thử, rồi phim nghiệm thu, có tiếng và nói đạt. Không ai thay được bước này.
- **SC-003**: Mỗi lỗi trong 18 lỗi đã gặp có một cảnh nhỏ dựng bằng lệnh của xưởng, xem bằng mắt là sạch, agent ngoài xác nhận.
- **SC-004**: 18 lỗi đã gặp gồm 15 lỗi máy đo được và 3 lỗi chỉ mắt thấy (bảng ở research R8). Máy bắt ít nhất 14 trên 15 lỗi đo được, và báo sai không quá 1 lỗi mỗi 10 cảnh sạch. Ba lỗi còn lại nằm trong bảng soi bằng mắt.
- **SC-005**: Phân bố của phim nghiệm thu nằm trong khoảng đo của mẫu, nới 5 điểm phần trăm: cỡ cảnh, góc máy; đổi nơi mỗi 2,0–3,7 giây (trung vị); không nơi nào chiếm quá 25 % số cảnh; 30–41 lần cắt mỗi phút.
- **SC-006**: Dựng hình đo trên phim nghiệm thu, quy ra phim 8 phút, không quá 6 giờ máy chạy trên máy chủ xưởng; sửa một cảnh 2 giây xong trong 5 phút.
- **SC-007**: Phim cũ: mọi mã theo dõi giống hệt trước, không mất duyệt nào; mọi bộ test đạt.

## Assumptions
- Điểm của agent dao động khoảng nửa điểm giữa các lượt, nên lấy trung bình ba lượt và chủ xưởng quyết cuối.
- Agent không nghe được tiếng. Phần tiếng chỉ đo được độ lớn và khớp giờ; nghe hay dở là chủ xưởng.
- Kết quả bằng mẫu ở 90 giây chưa chứng minh phim 8–10 phút. Phim dài là bước sau, có quyết định riêng.
- Dựng chỉ chạy trên máy chủ xưởng (Windows + WSL, GPU NVIDIA, Blender đã cài).

## Ngoài phạm vi
- Dựng lại trọn ba đoạn thử cũ (chỉ dùng lỗi của chúng để thử).
- Phim trọn 8–10 phút; lưu thành template; cầu nối Blender cho việc chạy trong app.
- Nhân vật 3D, đám đông trên 10 người, After Effects trong phim Remotion.
- Duyệt phong cách TOI-Histoire trong kho phong cách; phát hành bộ cài mới; đăng video.
