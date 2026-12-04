# Quy trình một tập dài như thousand-days

Từng bước làm tập What If dài 9 phút "thousand-days", theo đúng thứ tự đã làm, với số liệu thật, hai lần dừng hỏi credit, và các bẫy đã gặp.

## Tập phim

- **Đề**: nếu bạn phải sống dưới lòng đất một nghìn ngày. Tiếng Anh, 9 phút 05 giây giọng đọc (544,7 s).
- **Nhân vật**: Juno (vai chính), em gái Pim, Tavi, ông Bram, Dex, Giám đốc Osei. **Bối cảnh**: phòng ngủ, nhà ăn, kho, phòng điều khiển, cửa hầm.
- **Khuôn**: mở từ template `bunker-days` (lưu từ tập trước, bunker-dark).
- **Kết quả**: 16 chương, 187 shot, master −14,4 LUFS, đỉnh −1,4 dBTP.

Cách giao việc cho Claude (một câu là đủ):

> Làm tập What If dài tiếng Anh, theo template bunker-days: nếu phải sống dưới lòng đất 1000 ngày. Khoa học thật có nguồn. Kết bằng câu hỏi, Part one.

## Bước 0: mở phim

```sh
sh bin/studio remotion new thousand-days --template bunker-days
```

Claude mở việc trên sổ việc (`job start`), nên việc hiện trên app. Phim đang ở giai đoạn thử, nên Claude tự duyệt các điểm và chỉ dừng trước khi tiêu credit ElevenLabs.

## Bước 1: kịch bản theo chương

- 16 chương trên 7 nhịp của công thức What If; mỗi chương 400–900 ký tự.
- Chương nhịp 4 mang khoa học thật, có nguồn: thí nghiệm hang động của Siffre năm 1972, lượt 500 ngày trong hang (ngừng đếm ở ngày 65, đoán khoảng 160), vitamin D từ ánh nắng, ánh sáng trong nhà và cận thị, Biosphere 2 (oxy từ 21 % xuống 14,5 %), Mars-500.
- **Cú ngoặt**: đồng hồ hầm bị lên dây chậm (mười vòng thay vì mười bốn) để chia khẩu phần; bạn đếm bằng đồng hồ của ông Bram mới biết ngày thật.
- `script check` 10/10, biên tập độc lập 8/10 sau 3 vòng. Sau đó **không sửa chữ kịch bản nữa**, nếu không điểm Script quay về chờ duyệt.

## Bước 2: giọng đọc (dừng hỏi credit lần 1)

- Chọn giọng khớp người kể của video mẫu: cao độ khoảng 145 Hz, biên độ khoảng 14 cung, 2,65 từ mỗi giây.
- Model `eleven_multilingual_v2`, stability 0,38, similarity 0,8, style 0,4, tốc độ 0,97. Khoảng nghỉ: câu 0,42 s, câu hỏi 0,55 s, dấu phẩy 0,2 s, giữa chương 0,8 s.
- `sh bin/studio remotion wi thousand-days voice` in số ký tự từng chương rồi dừng. Bạn đồng ý thì chạy lại với `--yes`. Mỗi chương đọc riêng và cache riêng, nên sửa một chương chỉ đọc lại chương đó.
- Kết quả: `public/voice.wav` 544,7 s, `words.json`, `chapters.json`. Tổng khoảng 9.700 ký tự.

## Bước 3: bảng shot

- 187 shot. Chỉ cắt ở đầu câu; 90 giây đầu mỗi câu một shot.
- Luật nhịp tập dài: 90 s đầu ≥ 27 cắt mỗi phút (shot ≤ 3,2 s); phần sau ≥ 13 cắt mỗi phút, shot tới 12 s nhưng luôn có hành động bên trong.
- `qc plan` đạt. Bạn duyệt miễn luật "shot dài" cho 6 shot ở đoạn mở (S5, S9, S16, S28, S38, S43): mỗi shot là một câu dài hơn 3,2 s, nên Claude cho mỗi shot một hành động thật bên trong.

## Bước 4–5: storyboard và tự soi theo chương

- Code: `kinds.tsx` (bối cảnh, nhân vật, tư thế, đồng hồ ngày, kiểu shot), `inserts.tsx` (macro, sơ đồ, góc cao, qua vai, góc thấp), `shots.tsx` S1–S187.
- Mỗi chương: `remotion wi thousand-days stills --chapter C03`, rồi `wi board --chapter C03`, xem bảng, sửa.
- Tự soi 11 điểm cho cả 16 chương (`remotion selfcheck --chapter C03`, `--pass C03`). `qc shots` báo 7 khung mờ hoặc phẳng; sửa bằng chi tiết thật, không xin miễn. Duyệt điểm Shots.

## Bước 6: bản nháp và chuyển động

- `sh bin/studio remotion render thousand-days --no-mix` trên GPU: 31 phút cho cả tập.
- `remotion holds`: không shot nào đứng yên từ 3 s trở lên.
- Đo chuyển động. Lúc đầu 26 shot yếu, sửa trong 3 lượt `fix` (lưới động trên sơ đồ, bụi, quét sáng, nhân vật đung đưa, bóng đèn lắc, người đi trong S125). Kết quả: trung bình 4,23, khung đứng yên 0,1 %, trung vị 3,43, shot yếu 8/187 = 4,3 %.
- **Bài học máy quay**: để qua cổng chuyển động, bản đầu cho máy rung nhanh và zoom 25–40 % mỗi shot. Bạn thấy quá rung, quá zoom. Bản giao dùng **máy êm** (đẩy chậm ≤ khoảng 8 %, trôi chậm vài px). Cổng chuyển động không đạt nữa, và bạn chọn miễn cổng cho phim này. Từ đó luật là: chuyển động đến từ hành động trong khung, không thêm rung máy; cổng trượt thì hỏi bạn.

## Bước 7: âm thanh (dừng hỏi credit lần 2)

- Nhạc theo tâm trạng dùng lại của bunker-dark trong thư viện (0 credit), bed riêng `bed_thousand-days` đổi theo chương.
- 215 tiếng theo shot; 10 tiếng mới tạo bằng ElevenLabs (tiếng quạt thông gió, cửa sập, vô lăng, chốt cửa, ho, đám đông reo, thang, xèo xèo, chùm chìa khoá, gõ nồi), tổng khoảng 23,5 s. Claude in danh sách với `--dry`, bạn đồng ý rồi mới tạo.
- `wi mixcheck` còn 8 chỗ chồng tiếng, đều cố ý (tiếng nổ ở tiêu đề S32, cửa sập S19/S20).

## Bước 8: master và giao

- `sh bin/studio remotion render thousand-days` → `out/thousand-days-final.mp4`, −14,4 LUFS, −1,4 dBTP.
- `sh bin/studio qc thousand-days` đạt hết (6 miễn "shot dài" do bạn duyệt); `sh bin/studio publish thousand-days` đạt (gói đăng ở `publish/PUBLISH.md`).
- Bạn xem và duyệt, rồi mới thay bản trên app: `sh bin/studio film replace thousand-days …`, và đóng việc bằng `job done`.
- Sau đó lưu lại template `bunker-days` từ phim này (có máy quay êm), để tập sau mở ra là đúng ngay.

## Các bẫy đã gặp

- Sửa bất kỳ tệp nào làm nên hình sau khi đã duyệt Shots thì phải chạy lại `qc plan`, `qc shots` và duyệt lại trước khi `render`.
- Đổi `sound.events` thì phải chạy lại `wi sfx`; `render` một mình dùng lại tiếng cũ.
- Tiếng dài (quạt thông gió 10 s) đặt trên cảnh chèn tràn sang giọng của shot sau.
- Zoom lớn của máy quay cắt mất chủ thể: xem lại mọi bảng storyboard; vẽ tiền cảnh theo toạ độ màn hình.
- `wi board` đọc ảnh cũ nếu chưa chạy `wi stills` sau khi sửa code.
- Bối cảnh tối đo chuyển động thấp: thêm hành động thật trong khung (tay, tia sáng, mặt người), không thêm rung máy.
- Tập dài làm qua nhiều phiên: cuối mỗi phiên nói "đóng gói" để Claude ghi `films/<phim>/HANDOFF.md`.

## Làm một tập tương tự

1. Chọn đề và template (hoặc `--whatif` nếu chưa có template hợp).
2. Giao việc cho Claude bằng một câu như trên, nói rõ ngôn ngữ, độ dài, có cần khoa học có nguồn không.
3. Trả lời hai lần hỏi credit (giọng; nhạc và tiếng).
4. Xem bản cuối, ghi chú shot nếu cần sửa, duyệt thay bản trên app.
5. Thấy phim tốt thì bảo Claude lưu lại template cho tập sau.

## Đọc tiếp

- [Video Remotion](06-video-remotion.md)
- [Làm việc với agent](02-lam-viec-voi-agent.md)
