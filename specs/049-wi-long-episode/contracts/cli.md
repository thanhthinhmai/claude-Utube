# CLI: 049 (thêm vào lệnh `sh bin/studio remotion …`)

Phim có `chapters` trong `episode.json` (tập dài):

- `wi <phim> voice [--yes] [--only C03,C04]`
  - In mỗi chương một dòng: `C03 812 chars to read` / `C04 cached`, và dòng tổng.
  - Không có `--yes` mà còn chương phải đọc: mã 1, không gọi API.
  - Có `--yes`: đọc các chương thiếu, sửa mốc đầu câu, siết khoảng nghỉ, ghép, ghi `chapters.json`; in độ dài từng chương và tổng.
  - Hết credit hoặc API lỗi giữa chừng: giữ các chương đã đọc, mã 3, in các chương còn thiếu.
- `wi <phim> plan`: như cũ (tập chính).
- `wi <phim> stills [--chapter C03]`, `wi <phim> board [--chapter C03]` → `out/board-C03.jpg` (không `--chapter`: mỗi chương một bảng).
- `selfcheck <phim> [--chapter C03] [--init] [--set …] [--pass C03|S1,S2|all]`: thêm dòng tóm theo chương.
- `wi <phim> music [--dry]`
  - In tâm trạng, số giây cần sinh, cái đã có.
  - Không có `STUDIO_RM_PAID=1` mà cần sinh: mã 1.
  - Sinh xong thì dựng bed, ghi `sound.music.clip`.
  - `wi <phim> sfx` của tập dài tự chạy `music` trước (chỉ dựng bed nếu các đoạn đã có).
- `holds <phim>`: mỗi shot đứng yên một dòng `S40 still 3.4 s at 212.5 s: add an action`. Mã 0 hoặc 1.
- `render`, `fix`, `wi master`: như 048. Master của tập dài in thêm `opening cuts/min`, `rest cuts/min`, `chapters`, `shots`, `voice chars`, `music seconds`.

Mã: 0 đạt · 1 chưa đạt / cần đồng ý · 2 sai đầu vào · 3 dịch vụ lỗi.
