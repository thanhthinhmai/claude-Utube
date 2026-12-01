# Contract: lệnh của 043

Mã thoát chung: 0 đạt · 1 có lỗi chặn (kiểm) · 2 không chạy được (thiếu tệp, sai định dạng, không phải phim AE) · 3 thiếu bộ máy (Blender khi cần vẽ ảnh nền).

| Lệnh | Việc | Ra |
|---|---|---|
| `sh bin/studio learn grammar <bộ> [--write <style>]` | Đo ngữ pháp cắt từ nhãn hai lượt (R6) | in tóm tắt; `--write` ghi `my-styles/<style>/grammar.json` |
| `sh bin/studio angles map <phim> [--scene A] [--json]` | Kiểm `blocking.json`, vẽ sơ đồ | `angles/map-<cảnh>.png`; in mỗi shot: cảnh, hướng, phía, cỡ ước |
| `sh bin/studio angles suggest <phim> [--style S] [--scenes A,B] [--keep-chosen]` | Gợi ý theo chuỗi (R7–R8) | `angles/options.json`; in mỗi shot ★ và 1–2 phương án khác; mã 2 khi phong cách thiếu `grammar.json` hoặc nhãn (FR-013) |
| `sh bin/studio angles choose <phim> <S> <n> [--by claude\|owner]` hoặc `--all-star` | Ghi `shot_plan.<S>.angle` (+ `size`) | `--by owner` bị từ chối trong việc của app |
| `sh bin/studio angles plates <phim> [--chosen]` | Vẽ ảnh nền cho hướng được chọn mà còn thiếu (Blender, FR-011) | `ae/data/plates/<view>.png`, ghi `plate` vào `blocking.json`; mã 3 khi thiếu Blender |
| `sh bin/studio angles place <phim> <S> [--json]` | Chiếu chỗ đứng ra điểm ảnh + tỉ lệ rig cho jsx | `{who: {x, y, scale, flip}}` mỗi shot; jsx đọc `ae/data/place.json` |
| `sh bin/studio angles show <phim>` | In bảng shot: cảnh, hướng, cỡ, góc, khung, lỗi | |
| `sh bin/studio angles board <phim> [--scene A]` | Storyboard mỗi cảnh (R10) | `angles/board-<cảnh>.jpg` |
| `sh bin/studio qc angles <phim> [--json]` | Kiểm chỗ cắt (FR-005, FR-006) | tier `angles`; mã 1 khi còn lỗi chặn chưa miễn |
| `sh bin/studio qc except <phim> <S> cut_180\|cut_jump\|eyeline_flip\|travel_flip --reason "…"` | Miễn (chỉ người dùng) | từ chối khi `STUDIO_JOB` có |
| `sh bin/studio ae render <phim>` | thêm cổng `angles.gate()` | từ chối khi tier `angles` chưa chạy, cũ, hoặc còn lỗi chặn; phim không có `blocking.json` không bị chặn |

Dòng lỗi của `qc angles`: `  ✗ S3>S4 cut_180 @12.4s: camera on side B, scene line mom–kid on side A — move S4's view to side A, or add a shot on the line`.

API app (US4): `GET /api/v1/jobs/{id}/angles` → `{scenes: [{id, map_url, shots: [{shot, still_url, size, height, framing, view, issues: [...]}]}]}`; `GET /api/v1/jobs/{id}/angles-file/{path}` chỉ phục vụ tệp trong `angles/` và `camera/stills/`.
