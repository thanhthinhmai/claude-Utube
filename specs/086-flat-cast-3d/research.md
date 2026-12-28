# Research: 086

## R1. Vì sao tay bị cắt thẳng khi ôm
Bản thử đặt tay trước lên một tấm thứ hai, gần máy hơn thân. Khi hai người ôm nhau, tấm tay của người này và tấm của người kia nằm xen kẽ theo độ sâu, nên phần chồng nhau đổi thứ tự ở mép tấm và để lại đường thẳng (phong-v3, khung 177–242).
**Chọn**: vẽ chung một tấm trong lúc chạm. **Bỏ**: chỉnh độ sâu từng tay (vẫn cắt khi tay A trước B còn tay B trước A); nhân vật 3D thật (mất nét vẽ, trái phong cách mẫu).

## R2. Vì sao bộ kiểm cũ báo 0 lỗi
Nó chỉ kiểm tay đã khai `hold`, không biết đồ nào đáng lẽ phải có người cầm, và chỉ so dáng chứ không so nơi, giờ, đồ qua chỗ cắt. **Chọn**: đảo cách hỏi. Mọi đồ rời đất phải giải thích được; mọi khác biệt giữa cuối cảnh trước và đầu cảnh sau phải có lý do đã khai.

## R3. Đưa cảnh vào phim bằng đường nào
**Chọn**: chuỗi ảnh qua đường ảnh nền 085. Có sẵn kiểm ảnh, chia lượt nạp (trần 2 GB), sửa từng đoạn, duyệt, chép sang app. **Bỏ**: ghép video Blender thẳng vào master (mất Board và chữ đè, phải viết lại đường sửa); để fframes tự ghép người lên nền (mất bóng đổ và che nhau thật, chính là hai điểm mạnh của bản thử).

## R4. Khoá duyệt
Nếu khoá theo mã ảnh như 085 thì bản nháp cho Board và bản đủ khung khác mã, Board mất duyệt oan. **Chọn**: khoá theo code của cảnh, bộ nhân vật và bối cảnh nó dùng. Ảnh vẫn có mã riêng để kiểm hỏng tệp.

## R5. Số đo đã có (bản thử, RTX 5060, EEVEE 32 mẫu, 1080p)
- 0,7–2,0 giây mỗi khung khi chạy một hoặc hai lượt; 1–4 giây khi ba lượt cùng chạy. Một lượt một lúc là nhanh nhất tính tổng.
- Vẽ lớp nhân vật: dưới 20 giây mỗi cảnh. Bộ kiểm: 6–10 giây cho cả đoạn.
- Mẫu: 30–41 lần cắt mỗi phút theo danh sách cảnh đã gán nhãn (`profile/craft-labels.json`, `analysis/motion-depth.md` mục Rhythm). Số `cuts_per_min` 12,7 trong `summary.json` là bộ dò tự động đếm sót, **không dùng**.
- Mẫu có trung vị 26 nơi trong khoảng 180 giây được đo, nơi dùng nhiều nhất chiếm 17,6 % số cảnh. Phim 75–90 giây vì vậy cần khoảng 10 nơi hoặc góc riêng.
- Đẩy máy +6–13 %; đổi nơi trung vị 2,0–3,7 giây; tầm mắt 79 %, cao 7 %, thấp 4 %, qua vai và nhìn xuống khoảng 2 % mỗi loại (`references/round-head-3d/profile/summary.json`).

## R6. Chấm mù
Hai vòng trước người chấm biết đoạn nào là của ta. **Chọn**: cắt đoạn mẫu và đoạn của ta cùng cỡ, cùng độ dài, đổi tên ngẫu nhiên, cùng bộ mã hoá và độ nét, ba agent mới mỗi vòng, chấm cùng bảng tiêu chí, lấy trung bình. Đoạn mẫu chọn ngẫu nhiên. Trộn thêm một đoạn vòng 3 làm mốc thấp. Vòng nào mẫu không được khoảng 8 điểm trở lên hoặc mốc thấp không thấp hơn mẫu thì bỏ, chấm lại. Hạn chế: phong cách hai bên khác nhân vật nên agent có thể đoán ra; kết quả ghi rõ việc này. Ba vòng trước dùng một người chấm biết đáp án, nên không so thẳng điểm cũ với điểm mới.

## R7. Kết quả cổng 1 (2026-12-26)
Ảnh so với mẫu (v01, 573–586 s): `references/round-head-3d/trial/gate1.jpg`. Hai hàng đầu là mẫu, còn lại là của ta. Người làm tự so, chưa phải chấm mù.
- **Ôm** (H1–H3, 192 khung): đạt khi hai người vẽ trên một tấm, thứ tự lớp khai rõ. Không nhập hai tấm giữa cảnh: cắt vào lúc đã chạm.
- **Qua vai, máy đi vòng** (D1, D2): đạt. Tấm luôn xoay về ống kính, nên không có góc tối đa của tấm; giới hạn nằm ở hướng nhìn đã vẽ (mỗi hướng là một hình riêng).
- **Đầu xoay** (D3): trước, ba phần tư, nghiêng, sau nối liền trong một cảnh; đầu tròn vẫn khớp dàn nhân vật.
- **Khuỷu tay**: giải tay theo từng khung làm khuỷu lật bên (10 chỗ trong 17 cảnh). Cách chữa: một bên cho cả cảnh, làm mượt đường khuỷu qua các khung, bàn tay giữ nguyên. Phép kiểm chạy khoảng 2 giây, không cần dựng hình (`flips.py`).
- **Đồ trong tay**: đồ 3D phải dời dọc tia nhìn giống tấm tay, nếu không sẽ lệch khỏi tay.
- **Còn kém mẫu khi nhìn cạnh nhau**: nếp vải và hoạ tiết áo, ánh sáng trong nhà.
- **Chưa đo riêng**: bộ nhớ GPU cao nhất khi Blender và fframes chạy nối nhau.

## R7b. Kết quả cổng 2 (2026-12-26)
Đoạn thử "Hũ dưa", bảng đầy đủ ở `references/round-head-3d/trial/scores.md`.
- Vòng 1: của ta 7,07, mẫu 8,27, mốc thấp 7,13, cả ba báo lỗi chặn (bàn tay bị xén). Không đạt.
- Vòng 2: của ta 7,73, mẫu 7,87, mốc thấp 6,90, không lỗi chặn; mặt kém nhất là nhân vật, kém 0,63. **Đạt SC-001.** Mẫu sát ngưỡng hợp lệ; so với điểm mẫu vòng 1 thì kém 0,54.
- Vòng 3 (v3, vòng cuối): của ta 8,03, mẫu 8,13, mốc thấp 7,27, không lỗi chặn; mặt kém nhất là bối cảnh, kém 0,70. **Đạt SC-001**, mẫu hợp lệ. Cả ba còn chê tay chưa ôm hũ ở cảnh 3.
- Sau vòng 3 chủ xưởng cho làm tiếp phần B (2026-12-26); chưa có nhận xét riêng về tiếng.
- Công cụ cần thêm: tay ôm đồ vật, đồ vật đi qua ngón tay, báo khi hai cảnh liền nhau gần cùng khung, kiểm hình bị cắt ở mép tấm, hai tấm cắt nhau trong không gian.

## R8. 18 lỗi đã gặp và ai bắt
Số lỗi theo báo cáo vòng 3; N1, N2 là hai lỗi tự tìm.

| Lỗi | Phép kiểm |
|---|---|
| 1 tay cắt thẳng | `card_cut` |
| 2 cận mặt không có thùng | `cut_hold` |
| 3 đường đi ngược | `cut_heading` |
| 4 nắm tay cạnh thùng | `hand_off` |
| 5 thùng lơ lửng | `floating` |
| 6 khăn bay khi đứng yên | `stiff` |
| 7 đầu bị cắt | `face_cut` |
| 9 thảm khô rồi có vũng, 10 nắp thùng biến mất | `cut_prop` |
| 12 bà nhảy dáng, 16 tay gập khi ngồi | `pop` |
| 13 tay lún vào bàn | `sink` |
| 15 cốc nhảy lớp | `order` |
| N1 ngày thành đêm | `cut_time` |
| N2 một người hai nơi | `cut_twice` |
| 8 câu chốt yếu, 11 câu mở không có hình, 14 giọt mồ hôi sai chỗ | **mắt người**: bảng chấm kịch bản và bảng soi Board |

Đồ vật giữ trạng thái từ cảnh trước sang cảnh sau. Người viết chỉ khai khi trạng thái **đổi**, nên `cut_prop` không bắt khai hai lần.

## R9. Khác với plan khi viết code
- Bộ dựng viết bằng `.ts` trả chuỗi SVG (không phải React), vì Node phải tính hàng nghìn khung trong vài giây. Bản dựng nằm riêng ở `kit/stage`, không vào mã bộ dựng của phim nào.
- Một cảnh là một góc `stage_S12` trong `episode/plates.ts`; mã góc là mã dữ liệu mọi khung, nên nháp và đủ khung cùng mã (R4). `<Stage>` chính là `<Plate>`.
- `plates.check` so `own` và `set`; lệnh `stage` so thêm `kit` và `look`.
- `ff.py` không đổi; tấm trong suốt ở `tools/fframes/layers.py`.
- Bảng số của script bối cảnh đọc bằng `ast`; JPG không chỉnh màu sau Blender.
- Người chạm nhau: mỗi lớp mang một ma trận SVG thay vì dựng tấm chung mới.
- Thêm luật `elbows`. Đồ không bị coi là lún vào mặt đỡ mang chính tên nó.
- Bộ lỗi là `tests/remotion/stagefaults.py`, không phải tệp JSON, vì mỗi lỗi cần code cảnh.
- Báo cáo ngữ pháp (`stagegrammar.py`) chỉ nhắc, không chặn: số đo là gợi ý, mắt quyết.
- Camera đo cảnh từ máy đã tính của chính nó; `sound-suggest` đọc `events` và bước chân.

## R10. Đo trên phim nghiệm thu
**Tốc độ (SC-006)**, phim `banh-co-ba` 81,4 giây, 49 cảnh, 2443 khung, 1920×1080, RTX 5060:

| | Giây mỗi khung | Phim 8 phút |
|---|---|---|
| Lần đầu | 1,72 | 6,9 giờ |
| Sau khi sửa | 0,94 (38 phút cả phim, gồm vẽ lớp nhân vật) | khoảng 3,8 giờ |

- Tốn nhất là bóng của tấm trong suốt: EEVEE vẽ lại bóng ở mọi mẫu. Bóng nay do một lưới đặc cắt theo hình nhân vật; ảnh lệch trung bình dưới 0,1/255.
- Một Blender để GPU chờ phần lớn thời gian: từ 60 khung mỗi nơi trở lên thì chạy hai Blender cùng lúc.
- Gộp các khối tĩnh cùng chất liệu được ít; giữ vì không đổi ảnh.
- Sửa một cảnh (S38, 0,9 giây): vẽ 41 giây, `fix` 50 giây, tổng 91 giây (giới hạn 5 phút). 2162 khung ngoài đoạn chứa cảnh giống hệt `framemd5`; trong đoạn (khung 1577–1881, `fframes fix` vẽ cả đoạn) các cảnh khác chỉ lệch do nén lại, PSNR thấp nhất 44 dB. Bản trước còn ở `out/.prev/`.
- Sửa 7 cảnh (S3, S15, S22, S26, S29, S37, S38): 271 giây. Ghép tiếng và xuất phim: 106 giây.

**Cổng 3 (SC-001)**, ba lượt chấm mù, mỗi vòng dùng đoạn mẫu mới và giám khảo mới:

| Vòng | Phim | Mẫu | Mốc thấp | Mặt kém nhất |
|---|---|---|---|---|
| 1 | 7,47 | 8,20 | 7,40 | tay nghề 5,97 so với 7,60 |
| 2 | 7,27 | 8,17 | 6,90 | tay nghề 6,03 so với 7,57 |
| 3 | 7,83 | 7,93 | 6,83 | bối cảnh, ánh sáng 7,97 so với 8,63 |

Vòng 3 **đạt**: kém mẫu 0,10 (giới hạn 0,5), mặt kém nhất 0,67 (giới hạn 1,0), cả ba giám khảo không nêu lỗi chặn. Từng người (phim/mẫu/thấp): 8,0/8,1/6,8 · 7,7/7,6/6,9 · 7,8/8,1/6,8. Mẫu của vòng này được chấm thấp hơn hai vòng trước, nên khoảng cách thật có thể rộng hơn chút.
Sau khi chấm, sửa thêm S23 (chân xuyên đĩa) và S37 (đầu rời cổ áo, tạp dề nhảy chỗ khi chạm đất); bản giao khác bản được chấm ở hai cảnh này. Còn để lại: mảng mặt trắng nhìn từ sau gáy, Tí không thấy chân khi mặc tạp dề dài, hồ nước trông như nhựa.

**Bộ cảnh lỗi (SC-003)**: 32 cảnh đúng, dựng đủ khung, agent ngoài xem từng ba khung. Lượt đầu: chưa sạch.
- S13: tâm bàn tay chỉ cao hơn mặt bàn 3 cm, bàn che mất ngón. `sink` nay đòi 5 cm; phép này bắt thêm bảy cảnh trong phim nghiệm thu.
- S16: tấm hình xoay theo máy nên vạt áo lọt vào ghế. `card_cut` nay xét cả hai cạnh tấm.
- S32: lúc dừng, hai chân trôi về chỗ đứng. `walk` nay bước từng chân; `slide` hết bỏ qua đoạn chuyển.
- S1: tay xa của lead vẽ đè lên thân gran, lỗi `order` của chính cảnh thử.

**Tay sau khi giao** (2026-12-26): chủ xưởng thấy bàn tay và cánh tay chưa thật; hai agent so với video mẫu xác nhận. Bản cũ: bàn tay là một khối có ba vạch, cầm không ra cầm, 34/80 động tác tay xong trong 5 khung trở xuống (mẫu 7–9), xương co dưới 38 đơn vị ở 34 động tác. Sửa ở bộ dựng, không sửa từng cảnh:
- Bàn tay ghép từ ngón, lòng, ngón cái, mỗi phần một nét; dáng ngón đổi dần trong 4 khung; `split` cho đồ nằm giữa ngón và lòng tay.
- Ống tay thuôn, có cổ tay áo và cổ tay; tay buông không đối xứng gương.
- Đường tay cong, vai nhấc theo, cổ tay đi trễ; khuỷu trượt mượt cả cảnh (`glideElbow`): sát vai thì xương được ngắn tối đa một phần năm thay vì khuỷu quật vòng.
- Đo lại: 9/91 động tác xong trong 5 khung trở xuống, xương co ở 5; khuỷu nhảy nhiều nhất 26 đơn vị một khung (trước 89 khi chưa làm mượt).
