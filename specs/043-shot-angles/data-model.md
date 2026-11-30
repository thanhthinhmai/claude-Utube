# Data Model: Chọn góc máy

## `films/<phim>/blocking.json` (Sơ đồ bối cảnh, viết bởi Claude; xem contracts/blocking.md)

```json
{
  "version": 1,
  "sets": {
    "kitchen": {
      "floor": [[-3, -1.5], [3, 5]],
      "can_render": true,
      "views": {
        "k_wide": {"frm": [0, -1.2, 1.5], "look": [0, 4.4, 1.1], "lens": 24, "plate": "ae/data/plates/k_wide.png"}
      }
    }
  },
  "scenes": [
    {"id": "A", "set": "kitchen", "shots": ["S1", "S2", "S3"],
     "cast": {"mom": {"at": [-0.8, 2.6], "face": [1, 0], "h": 1.6}, "kid": {"at": [0.9, 2.6], "face": [-1, 0], "h": 1.3}},
     "pair": ["mom", "kid"]}
  ],
  "shots": {
    "S1": {"view": "k_wide", "frame": ["mom", "kid"]},
    "S2": {"view": "k_ots_kid", "frame": ["kid", "mom"], "cast": {"kid": {"face": [-1, 0.2]}}, "line_reset": false}
  }
}
```

- `sets.<id>.views.<v>`: Hướng máy. `frm`, `look`: [x, y, z] mét; `lens`: mm (36 mm phim). `plate`: đường dẫn tương đối trong phim, hoặc vắng = "cần ảnh nền mới". `height` (eye/high/top/low) **tính ra** từ góc nghiêng: |pitch| < 12° → eye; nhìn xuống 12–50° → high; > 50° → top; nhìn lên > 8° → low.
- `scenes[]`: Cảnh: một bối cảnh, danh sách shot liền nhau (theo thứ tự `film.json → shots`), `cast` = chỗ đứng `at` [x, y], hướng mặt `face` (vectơ trên sàn), chiều cao `h` (m); `pair` = cặp chính (tuỳ chọn).
- `shots.<S>`: `view` (khoá trong `views` của bối cảnh của cảnh), `frame` (người trong khung, người chính đầu tiên), `cast` ghi đè chỗ đứng/hướng mặt từ shot này trở đi trong cảnh, `path` [[x,y],…] khi đi, `line_reset` true khi người hoặc máy đi qua đường trong shot.
- Validation: mỗi shot của `film.json → shots` thuộc đúng một cảnh hoặc là `insert` (không có trong `scenes` → không kiểm 180°); `view` tồn tại; người trong `frame` có trong `cast`; chỗ đứng nằm trong `floor`.

## `my-styles/<style>/grammar.json` (Ngữ pháp cắt, viết bởi `learn grammar`)

```json
{"version": 1, "source_set": "whatif-long", "shots_n": 2662, "cuts_n": 2600,
 "step_share": {"0": 0.361, "1": 0.453, "2": 0.146, "3+": 0.040},
 "direction_share": {"tighter": 0.328, "looser": 0.311, "same": 0.361},
 "run_p95": 3, "run_max": 10,
 "angle_share": {"eye": 0.912, "ots": 0.041, "high": 0.030, "top": 0.012, "low": 0.005},
 "high_by_size": {"huge": 0.218, "wide": 0.02},
 "framing_share": {"single": 0.30, "two": 0.26, "group": 0.19, "crowd": 0.16, "none": 0.09},
 "pairs": {"wide|eye|two>med|eye|single": {"n": 120, "p": 0.046, "evidence": ["v05:S116>v05:S117"]}},
 "end": {"dur_over_median": 1.9, "pull_share": 0.42, "evidence": ["v01:S180"]},
 "same_place_same_size_angle_change": 1.0}
```

## `films/<phim>/angles/options.json` (Phương án, viết bởi `angles suggest`)

```json
{"version": 1, "made_at": "…", "style": "bright-suburb", "fingerprint": "…",
 "shots": {"S2": {"options": [
   {"n": 1, "star": true, "size": "med", "height": "eye", "framing": "ots", "view": "k_ots_kid",
    "needs_plate": true, "frm": [..], "look": [..], "lens": 35, "start_scale": 1.0,
    "evidence": {"pair": "v05:S116>v05:S117", "frames": ["camera/v05-S116-a.jpg"]},
    "why": "two→ots, 1 step tighter (45 % of cuts), same side of the line"}],
   "chosen": 1, "by": "claude"}}}
```

## `film.json → shot_plan.<S>.angle` (lựa chọn, viết bởi `angles choose`)

`{"view": "k_ots_kid", "size": "med", "height": "eye", "framing": "ots", "option": 1, "by": "claude|owner"}`. Khi có, `shot_plan.<S>.size` được đặt bằng `angle.size` và `camera suggest` dùng cỡ đó.

## `checks.json → tiers.angles` (kết quả `qc angles`)

`{"pass": bool, "fingerprint": "…", "issues": [{"cut": "S3>S4", "shot": "S4", "t": 12.4, "rule": "cut_180", "severity": "block", "have": {...}, "want": {...}, "fix": "…"}], "warnings": [{"rule": "grammar_step", "have": {...}, "want": {...}}], "measures": {...}, "map_missing": false}`. Miễn qua `tiers.add_exception(shot, rule)`; trạng thái "đã miễn" hiện trong `issues[].excepted`.
