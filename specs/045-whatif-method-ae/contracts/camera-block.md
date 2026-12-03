# Contract: khối camera (shot_plan.<S#>.camera) và bộ dựng AE

Khối cũ của specs/039 giữ nguyên: `size`, `move` (static, push, pull, pan), `start{scale,cx,cy}`, `zoom_pct`, `rate_pct_s`, `drift_px[x,y]`, tuỳ chọn `ease`, `ease_ae`, `fit_k`, `transition`. `cx`, `cy` tính theo phần trăm khung (0–100), như validator `_check_camera` của `tools/ae/film.py`. Khi khối không có trường mới, `CU.planCam` đi đúng nhánh cũ và dựng ra cùng khoá (SC-008, `tests/ae/fixtures/legacy_cam_keys.json`).

Trường mới (specs/045, chỉ ghi khi có):

```json
{
  "size": "med", "move": "run-in", "runin_p": 1.6,
  "start": {"scale": 1.2, "cx": 50, "cy": 50}, "zoom_pct": 6.0, "rate_pct_s": 2.0, "drift_px": [0, 12],
  "float": {"amp": 0.25},
  "hits": [{"cue": "c14", "kind": "shake", "amp": 0.6, "decay": 0.25}, {"cue": "c15", "kind": "flash"}],
  "source": "user-rule",
  "evidence": ["v03_S012_a.jpg"]
}
```

`follow` (đường Catmull-Rom qua các điểm; `path_len` là độ dài shot khi viết đường, `t` co giãn theo độ dài mới):
```json
{"move": "follow", "path": [{"t": 0, "cx": 30, "cy": 55, "scale": 1.05}, {"t": 1.4, "cx": 50, "cy": 50, "scale": 1.08},
                            {"t": 3.0, "cx": 70, "cy": 50, "scale": 1.1}], "path_len": 3.0, "lag": 0.12}
```

Đường máy (`tools/ae/campath.py`, ES3 cùng số trong `lib.jsx`, kiểm từng khung bằng `tests/ae/test_campath.py`):
- `run-in`: u = 1 − (1 − s)^p, tốc độ khung 0 = p × trung bình, dừng êm ở cuối. `push`/`pull` có trường mới đi đường smoothstep (khi có `ease_ae`).
- `float`: tổng 3 sin mỗi trục (y nhỏ hơn, × 0.6), biên độ `amp` % chiều rộng, pha từ `seed`. Bundle tự đặt `seed` từ băm tên phim + shot nên hai lần dựng ra cùng khoá. Không xoay (chỉ dịch).
- `hits`: rung `amp/100·W·e^(−t/decay)·sin(2π·18·t)` cộng vào vị trí; chớp là lớp trắng `FLASH` 0 → 60 % → 0 trong 4 khung. Bundle điền `t` (giây trong shot) từ `soundplan.resolve()`; cue bị dropped, thiếu hoặc nằm ngoài shot thì hit bị bỏ và `ae build` in một dòng `camera: …`.

Luật kiểm (`campath.check`, gọi từ `_check_camera` và `camsuggest.validate`):
- `run-in`: `runin_p` 0.8–3 (tốc độ khung 0 ≥ 80 % trung bình).
- `follow`: `path` ≥ 3 điểm `{t, cx, cy, scale}`, `t` tăng từ 0 và không quá `path_len`, `scale` 0.5–4. `lag` 0–0.5 s.
- `float.amp` 0–1.0 (% chiều rộng); `false` là tắt.
- `hits[]`: `{cue, kind: shake|flash}`, `amp` 0–2, `decay` 0.05–2 s. `camsuggest.validate` thêm: `cue` phải có trong `sound/plan.json`.
- `source`: `evidence` (cần `evidence` không rỗng), `user-rule` (float và run-in mặc định của phim What If), `owner`.
- `shot_plan.<S>.move` (tên của specs/038) ghi `push` cho run-in, `pan` cho follow.

Lệnh: `camera float <phim> S# <amp|off>`, `camera hit <phim> S# <cue> shake|flash|off [--amp --decay]`. Cả hai đổi khối đã chọn và phương án đang chọn trong `camera/options.json`, rồi báo nếu đường lộ mép (`camsuggest.exposed`, tính bằng Python trước khi dựng).

Phương án của phim What If (`film.json` `method: whatif`): push đổi thành run-in (`runin_p` 1.6), mọi phương án có `float {amp: 0.25}`; khối của người làm phim (ref `film`) và khối `by_user_request` giữ nguyên.

Bộ dựng AE (`tools/ae/kit/lib.jsx`):
- `CU.planCam(comp, id, skip)`: khối có trường mới (`CU.camNew`) đi `CU.planCamNew`: khoá CAM mỗi khung từ `CU.camPathFrames(c, W, H, dur, fps)` → `{frames, flash}`, đường đã chọn thắng đường đo (`data/motion`). Khối cũ đi nhánh cũ.
- `CU.camInside` kiểm cửa sổ mỗi khung (đã gồm float và rung) với `CU.BOUNDS`.
- `CU.plate(comp, "S#")`: đặt plate Blender `data/plates/S#.png`, phóng theo `overscan` trong `S#.json`, và đặt `CU.BOUNDS` thành vùng rộng hơn.

Shot Blender (R8): máy Blender luôn đứng yên.
- Shot dựng bằng Blender: `blender/bundle.py` tính sẵn `camera.path2d` (mỗi khung `[t, cx %, cy %, scale]`) và `overscan`; `kit/camblock.py` trả `move: "path"`, `kit/camera.py` khoá `lens` và `shift` mỗi khung (crop 2D chính xác, không thị sai).
- Plate cho AE (`blender plate`): khi khối của shot đích có trường mới, plate vẽ máy đứng với lens ngắn đi `overscan` lần và ghi `S#.json {"overscan"}`; máy 2D chạy trong AE. `overscan = max(bề rộng đường cần, 1 + 2·(float.amp + rung lớn nhất)/100) × 1.02`, không viết tay.
