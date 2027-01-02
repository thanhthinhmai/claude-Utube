# Người phẳng trong bối cảnh 3D

Phần của skill `film-make`; luồng chung ở [SKILL.md](SKILL.md).

## Người phẳng trong bối cảnh 3D (specs/086)
Dùng khi người dùng muốn nhân vật vẽ phẳng đi lại, cầm đồ, ngồi, ôm nhau trong phòng và phố 3D (kiểu kênh kể chuyện đầu tròn). Chỉ trên máy chủ xưởng (cần Blender 5.2, fframes và GPU), từ chat hoặc trong việc của app (specs/087): cùng lệnh, việc của app xin lõi dựng hộ. Phim mới: `sh bin/studio remotion new <phim> --look stage` (hai cảnh mẫu, một bối cảnh, hai người; thay hết bằng của phim). Không trộn với `withCam`.
- Bối cảnh chỉ dùng `k`, phép tính, danh sách, hàm thường: không `import`, không `class`, không tên có gạch dưới ở đầu. Dòng bị từ chối thì sửa dòng đó. Chat cũng soi như app; chỉ khi chủ xưởng đồng ý chạy một bối cảnh không qua soi thì dùng `sh bin/studio blender trust <phim> <bối cảnh>` (đổi tệp là phải tin lại, việc của app không dùng được).
- Trong việc của app, một lệnh có thể bị cắt sau ít phút: xin vài cảnh mỗi lệnh (khoảng 400 ảnh), bị cắt thì chạy lại đúng lệnh đó, nó vẽ nối. Chờ GPU là bình thường, không tìm đường vòng.
- **Design không chờ cảnh** (specs/089): bảng nhân vật, đồ vật vẽ được ngay khi có `cast.ts`. Bảng bối cảnh cần một cảnh nháp của nơi đó: `remotion stage <phim> <một cảnh mỗi nơi> --draft`, không vẽ nháp cả phim. `design build` để lại đúng các bảng còn thiếu cảnh (mã 1, nêu lệnh); `design send <phim> --group cast` gửi riêng nhân vật trước.
- `--draft` cả phim trước Animatic, Camera, Board; đủ khung cho các cảnh của phần trước khi dựng Video phần đó.
- **Phần đầu trước** (specs/089): phim quy trình đầy đủ > 90 giây, ≥ 2 phần: `stage` không `--draft` từ chối cảnh ngoài phần đầu cho tới khi video phần đầu được duyệt. Đặt phần đầu dài 60–90 giây, làm trọn tới Video, gửi duyệt, rồi mới vẽ tiếp. Không tự duyệt để qua luật này.
- **Soi bối cảnh** (specs/089): viết xong bối cảnh và cảnh thì `remotion stage <phim> --probe` (cũng tự chạy trước mỗi lượt vẽ). Chặn: `set_sky` (trời lộ trên đầu tường), `set_dark`, `set_burnt`; nhắc: `set_bare`. Mở ảnh ở `out/stage/probe/`, sửa bối cảnh. Phòng trong nhà phải có `LIGHT` `kind` `POINT` hoặc `AREA`: `SUN` được coi là ngoài trời nên không soi trời lộ và tường trống. Miễn chỉ người dùng.
1. **Kịch bản**: viết bảng shot (nơi, giờ, cỡ, góc, hành động, lời), rồi chấm theo bảng dưới bằng một agent độc lập. Sửa đến khi mọi mục đạt.
2. **Giọng** trước, độ dài shot theo lời. Giọng trả tiền thì hỏi số credit trước.
3. **Bối cảnh**: mỗi nơi một script `blender/sets/<nơi>.py`, đủ `PROPS`, `SURFACES`, `SPOTS`, `LIGHT`. Xem cạnh khung hình mẫu.
4. **Cảnh**: `episode/stage/cast.ts`, `S<n>.tsx`. Sau mỗi nhóm cảnh: `sh bin/studio remotion stage <phim> --check` đến khi sạch. Chỗ cắt đổi giờ hay đổi đồ có chủ ý thì ghi vào `ledger.json` kèm lý do.
5. **Nháp**: `remotion stage <phim> --draft`, ghép bảng ảnh, soi bằng bảng dưới. Sửa rồi vẽ lại đúng cảnh đã sửa.
6. **Tiếng**: `remotion sound-suggest <phim>` liệt kê bước chân, gõ cửa, đặt đồ theo giây của phim.
7. **Đủ khung**: `remotion stage <phim>` (khoảng 0,5 giây mỗi khung ở 16 mẫu, phim 8 phút khoảng 2 giờ; thời gian thật ở `out/stage/timing.json`), rồi `remotion render <phim>`. Sửa một cảnh: `remotion stage <phim> S12` rồi `remotion fix <phim> S12`.

**Bảng chấm kịch bản** (agent độc lập, từng mục đạt hoặc không, kèm dòng dẫn chứng):
- Câu mở có hình: ai làm gì, ở đâu, thấy được ngay ở shot đầu, không phải lời chung chung.
- Mỗi shot có một hành động nhìn thấy; bỏ lời đi vẫn hiểu chuyện.
- Nhân vật chính muốn một điều cụ thể, việc họ làm khiến chuyện nặng hơn, rồi phải trả giá.
- Đồ vật gieo ở đầu quay lại ở cuối; không chi tiết nào chỉ xuất hiện một lần mà quan trọng.
- Câu chốt là hành động hay lời thoại lật nghĩa câu mở, không phải câu dạy đời.
- Đổi nơi hoặc góc mỗi 2–3,7 giây, không nơi nào quá 25 % số shot, có cả cỡ rất rộng và rất gần.
- Không chép nhân vật, câu hay tình tiết của kênh mẫu.

**Bảng soi mắt** (ba lỗi máy không thấy, rồi các chỗ hay sai):
- Shot đầu và shot cuối nói được chuyện khi tắt tiếng.
- Giọt mồ hôi, nước mắt, vệt chuyển động nằm đúng chỗ trên người, hiện đúng lúc.
- Người đang nói quay mặt vào máy, đồ cầm không che miệng, tay không che mắt.
- Ngón tay chỉ không chạm mặt người khác, không ra cử chỉ khiếm nhã.
- Mặt trong khung cận: đủ hai mắt và miệng. Máy không nằm trong tường nhà đối diện.
- Xem liền các khung quanh mỗi chỗ cắt: hướng đi, đồ trong tay, dáng nối được.
