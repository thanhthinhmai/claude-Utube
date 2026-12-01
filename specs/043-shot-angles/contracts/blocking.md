# Contract: blocking.json và phép chiếu

Định dạng: data-model.md. Phép chiếu (giống `films/move-demo/plan/proj.py`, ảnh 1920×1080, phim 36 mm):

- `f = lens / 36 · 1920`; `fw = norm(look − frm)`; `rt = norm(fw × (0,0,1))`; `up = rt × fw`.
- Chiếu điểm p: `x = 960 + f·dot(p−frm, rt)/dot(p−frm, fw)`, `y = 540 − f·dot(p−frm, up)/dot(p−frm, fw)`.
- Người ở `at` cao `h`: chân = chiếu (at, 0); đỉnh đầu = chiếu (at, h); chiều cao px = chân.y − đầu.y; tỉ lệ rig ball@3 = px / 1260 · (1,3 / h_rig) với kid 1,3 m (rig adult/toddler giữ tỉ lệ mỗi mét).
- `flip` của rig = dấu `dot(face, rt)` (< 0 → nhìn sang trái màn hình).
- Người sau máy (`dot(p−frm, fw) ≤ 0,3`) không vào khung; người có chân ngoài [−0,1·W, 1,1·W] báo `off_frame`.
- Cỡ cảnh (R5) dùng chiều cao px của người chính đầu tiên trong `frame` chia 1080, nhân `start_scale`.

`angles place` ghi `ae/data/place.json`: `{"S2": {"kid": {"x": 1210, "y": 980, "scale": 0.62, "flip": -1}, …}}` để jsx gọi `CU.char(id, CU.place("S2", id))`.
