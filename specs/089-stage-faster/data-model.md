# Data model

- **film.json** `samples`: 16 | 32; vắng = 32. Luật chờ phần đầu suy từ `workflow` và các phần, không có khoá riêng.
- **out/stage/timing.json** `{"runs": [{at, quality, samples, frames, scenes, solve_s, cards_s, blender_s, load_s, total_s}]}`, giữ 50 lượt gần nhất. `cards_s` và `blender_s` chồng lên nhau nên tổng có thể lớn hơn `total_s`.
- **out/stage/probe.json** `{"<nơi>[.<giờ>]": {key, at, views: [{shot, sky, dark, burnt, bare}], picture}}`. `key` = bối cảnh + giờ + góc máy + bản của bộ soi.
- **Lỗi soi**: cùng dạng lỗi của `stagecheck` (`rule, severity, ref, what, fix, excepted`), `ref` là tên nơi.
- **out/parts/parts.json → parts.<phần>.draw**: `{frames, seconds, per_frame, left_frames, left_s}`, ghi lúc `video send`.
- **Yêu cầu vẽ của app**: thêm `samples` (16 | 32) cho `stage`; loại `probe` với `items: [{id, place, variant, key, data: {cams: [...]}}]`.
