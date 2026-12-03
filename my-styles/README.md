# Phong cách riêng

Danh mục các phong cách riêng của xưởng. Mỗi phong cách nằm trong `my-styles/<slug>/` với cùng định dạng như phong cách của thư viện: `STYLE.md` (khung 11 mục), `CHANGES.md`, `style.json`, `DEMO.md`, `demo/`.

Phong cách ở đây được đưa vào git và đi cùng repo. Khi người dùng nhắc tên một phong cách, tìm ở đây trước, rồi mới tới thư viện.

| Slug | Tên | Dựa trên | Nguồn | Ngày lưu |
|---|---|---|---|---|
| toi-tram | Quiet Night | scifi-toon | learned (5 video) | 2026-11-06 |
| dusk-hypothetical | Dusk Hypothetical | brick-toy | learned (10 video nhiều view nhất, trọn phim; học lại 2026-11-13), phim mẫu cũ (`demo/`, 23,6 s, làm trước khi học lại) | 2026-11-12 |
| sketch-explainer | Sketch Explainer | halftone-dossier | learned (12 video); bộ dựng SVG `kit/` (specs/028), phim mẫu `demo/` (48,9 s) | 2026-11-19 |
| bright-suburb | Bright Suburb Hypothetical | memphis-diorama | learned (12 video) | 2026-11-28 |
| whatif-ngu-ho | whatif-ngu-ho (template Remotion) | — | template từ phim `whatif-ngu-ho` (specs/052): 25 phần vẽ riêng, 15 chương | 2026-12-03 |

## Template Remotion (specs/052)

Thư mục có `style.json → "source": "remotion-template"` không phải phong cách học từ video mà là **khuôn của một phim Remotion** của xưởng: phần vẽ riêng (bối cảnh, đạo cụ, hiệu ứng, trang phục), look, giọng, khoảng lặng, nhạc theo tâm trạng và khung chương. Không có kịch bản, shot hay âm thanh của phim gốc. `STYLE.md` tự sinh, liệt kê từng phần và ảnh xem trước.

```bash
sh bin/studio remotion template save <phim> <tên>       # lưu khuôn (--force để cập nhật)
sh bin/studio remotion template list                    # các template
sh bin/studio remotion new <phim-moi> --template <tên>  # phim mới từ khuôn
```
