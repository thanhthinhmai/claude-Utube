# Implementation Plan: Luật đa dạng bối cảnh cho phim What If dài

**Branch**: `064-set-variety` | **Date**: 2026-12-08 | **Spec**: [spec.md](spec.md) | **Mức**: Nhẹ

## Summary

Phim What If dài sẽ được kiểm đa dạng bối cảnh ở ba chỗ:
- `qc plan` chặn khi một cửa sổ 146 s lặp bối cảnh (`set_share`, `set_top3`) hoặc lặp một kiểu hình (`design_repeat`);
- `script check` cảnh báo khi một đoạn có ít mốc nơi/lúc/vật mới (`script_anchors`);
- `learn variety` đo các ngưỡng đó trên bộ mẫu và ghi vào `variety.json` của phong cách. Ngưỡng mặc định đo từ `whatif-long`, nằm trong `tools/remotion/variety.json`.

## Technical Context

- Python 3 (stdlib), như `tools/filmcheck/` và `tools/style-learn/sl/`. Không thêm gói nào.
- Không sửa `tools/remotion/wi/` (luật của 044/048) và không sửa `lib/`.
- Test: `tests/run.sh` (filmcheck: `tests/filmcheck/`) và `tests/learn/run.sh`.

## Constitution Check

- VI (không sửa `lib/`): đạt, không đụng tới.
- VIII (học bằng đo): ngưỡng bối cảnh là số đo của bộ mẫu, có bằng chứng. Riêng ngưỡng lặp kiểu hình (3) là luật xưởng, được ghi `"design_repeat_source": "studio"`.
- Bản quyền: `variety.json` chỉ ghi số, tên bộ và số video; không ghi tên kênh hay câu chữ.
- Miễn luật chỉ do người dùng: dùng cách chặn sẵn có trong `tiers.add_exception`, tức chặn khi có `STUDIO_JOB`, như `ANGLE_RULES`.

## Design

### Dữ liệu
- `episode/episode.json → shots[]`: đã có `set`; thêm `design` (`<loại>:<vật>` hoặc một từ).
- `rmfilm.shots()` đọc `set` và `design` từ `episode.json → shots` trước, rồi tới `timeline.json → shots`, rồi tới `size`, vì bước wi nguyên bản không chép `set` sang `timeline.json`.
- `episode.json → script[]` (mỗi phần tử là một đoạn): thêm `at: [cụm chữ…]`.
- `variety.json`, cho phong cách và cho mặc định:
  ```json
  {"window_s": 146, "min_film_s": 60, "set_share_max": 0.22, "set_top3_max": 0.47, "design_repeat_max": 3,
   "design_repeat_source": "studio", "anchor_every": 2, "anchor_gap_max": 3,
   "evidence": {"set": "whatif-long", "videos": 12, "windows": N, "measured": "2026-12-08",
                "median": {...}, "p25": {...}, "p75": {...}}}
  ```

### Mã
- `tools/filmcheck/variety.py` (mới):
  - `thresholds(d)`: `my-styles/<film.json→template hoặc style>/variety.json`, nếu không có thì mặc định `tools/remotion/variety.json`;
  - `windows(shots, dur, w)`: cửa sổ liền nhau; cửa sổ cuối ngắn hơn w/2 thì gộp vào cửa sổ trước; phim ngắn hơn w thì cả phim là một cửa sổ. Thời lượng của shot cắt theo biên cửa sổ;
  - `rules(d, shots, dur, exc)`: trả về các lỗi `set_share`, `set_top3`, `design_repeat`, và cảnh báo `set_missing`, `design_missing`. Shot được miễn `design_repeat` không được đếm. `set_share`/`set_top3` gắn `ref` = shot đầu cửa sổ, nên `qc except` theo shot đó miễn cả cửa sổ;
  - `anchors(ep)`: tách câu bằng `script.sentences`, tìm từng mốc (không phân biệt hoa thường), đếm mốc mới, tìm dải câu không mốc. Trả về các cảnh báo.
- `plancheck.run`: khi `stylerefs.is_whatif(d)` và độ dài ≥ `min_film_s`, cộng `variety.rules(...)` vào danh sách lỗi và ghi số đo vào `m["variety"]`.
- `tiers.EXCEPTABLE` thêm `set_share`, `set_top3`, `design_repeat`; đưa vào nhóm chỉ người dùng được miễn (`VARIETY_RULES`, chặn khi có `STUDIO_JOB`).
- `script.check`: phim What If dài thì thêm các cảnh báo từ `variety.anchors` (mức `warn`).
- `tools/style-learn/sl/variety.py` (mới) và `learn variety <bộ> [--window 146] [--write STYLE]` trong `learn.py`:
  - đọc `profile/v*/shots.json` (`set`, nếu thiếu thì `labels.a.place`) và `words.json`;
  - đo theo cửa sổ: số bối cảnh, phần của bối cảnh đầu, phần của 3 bối cảnh đầu, số lần lặp nhiều nhất; theo cả video: số giây mỗi lần đổi chỗ, số câu mỗi lần đổi chỗ;
  - ngưỡng = trung vị + 0,005, làm tròn 2 chữ số.
- `tools/remotion/variety.json`: chạy `learn variety whatif-long` rồi ghi vào đây.
- Tài liệu:
  - skill `film-make`: mục What If dài;
  - `tools/remotion/CLAUDE.md`: một dòng.

## Rủi ro
- Đổi `rmfilm.shots()` làm `set` khác đi với phim Remotion cũ, vì giờ đọc từ `episode.json`. Ảnh hưởng: `shots.json` xuất ra có `set` thật thay cho cỡ cảnh. Tầng 2 chỉ dùng `set` để ghi nhãn, nên không chặn gì mới. Test Remotion sẽ báo nếu có.
