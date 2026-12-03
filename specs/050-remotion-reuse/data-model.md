# Data Model: 050

## Hồ sơ dựng: `films/<phim>/out/build.json` (đã có, thêm khoá)

| Khoá | Kiểu | Ý nghĩa |
|---|---|---|
| `reuse_key` | str (16 hex) | Khoá hình chung (research R1) của video thô hiện có |
| `scale` | number | Tỉ lệ dựng (1 = đủ cỡ) |
| `audio_key` | str (16 hex) \| null | Khoá tiếng (R2) của tiếng trong video thô; null = không cache được |
| `sound` | `"reused"` \| `"rendered"` | Lần này tiếng được dùng lại hay dựng lại |
| `reused` | int | Số shot giữ nguyên khung từ video thô trước |
| `drawn` | list[str] | Các shot được vẽ lần này (rỗng = không vẽ gì) |
| `segments_key` | str (16 hex) \| null | Danh sách và độ dài shot. null sau một fix khi phần chung đã đổi |
| `frames_gen` | int | Tăng mỗi khi khung của các shot không đổi có thể khác đi (vẽ toàn phim, fix phải mã hoá lại) |
| `why_full` | str \| null | Lý do vẽ lại toàn phim: `"fresh"`, `"no record"`, `"kit or shared code changed"`, `"shot lengths changed"`, `"scale changed"`, `"software render"`, `"frame count"` |

Các khoá cũ được giữ: `kind`, `at`, `kit_hash`, `film_hash`, `total`, `shots`, `renderer`, `frames_ok`, `black`, `shot_hashes`, `kit_files`, `prev`. Lần dựng dùng lại toàn bộ có `kind` = `"render"` và `drawn` = `[]`.

Chuyển trạng thái: chỉ ghi sau khi video thô mới đã kiểm số khung. Bị ngắt thì hồ sơ cũ giữ nguyên.

## Tiếng đã lưu: `films/<phim>/out/.cache/sound-<audio_key>.aac`

- Chỉ giữ một tệp. Khi lưu tệp mới thì xoá tệp cũ.
- Kèm `sound-<audio_key>.json` ghi `sha256` và số giây. Hợp lệ khi tên khớp `audio_key` hiện tại, `sha256` khớp (tệp không bị cắt hay hỏng), và độ dài lệch ≤ 0,15 s so với `total/fps`. AAC có đệm 1024 mẫu ở hai đầu, nên ngưỡng 1 khung là quá chặt.

## Số đo qc theo shot: `films/<phim>/.check/shots/frames.json` (mới, phim Remotion)

```json
{"version": 1, "base": "<16 hex>", "mode": "video|gpu|software", "shot_hashes": {"S1": "…"},
 "frames": [{"key": "S1", "shot": "S1", "t": 1.2, "file": ".check/shots/S1.jpg", "m": {…}, "texts": […], "focus": {…}}],
 "motion": [{…}]}
```

- `base`: SHA-256 của khoá hình chung, chế độ vẽ dự kiến (`video`/`still`), `frames_gen` (chế độ video), bản nhãn, đầu vào kế hoạch, phong cách, template, `public/voice.wav` và `episode/words.json`.
- Tập đo lại khi `base` trùng: các shot có mã khác hoặc không có trong `shot_hashes`, cùng shot liền trước và liền sau trong `timeline.segments`.

## Nhãn shot: `films/<phim>/.check/labels.json` (đã có, thêm khoá)

- Thêm `shot_hashes`: mã shot lúc gán nhãn.
- Khi `fingerprint` khác nhưng `labeler` giống và `shot_hashes` có, chỉ gán nhãn lại cho tập đo lại. Nhãn của các shot khác giữ nguyên.
