# Data Model: 051

## Số đo gốc theo chế độ: `films/<phim>/.check/shots/frames-<video|still>.json`

Giống `frames.json` của 050 (`specs/050-remotion-reuse/data-model.md`), thêm hai điểm:

- Tên tệp theo chế độ: `video` (khung cắt từ video thô) hoặc `still` (Remotion vẽ, `mode` là `gpu` hoặc `software`).
- Mỗi phần tử của `frames` và `motion` có thêm `sha`: 16 ký tự hex đầu của SHA-256 ảnh `file` lúc ghi.

```json
{"version": 1, "base": "<16 hex>", "mode": "video|gpu|software", "shot_hashes": {"S1": "…"},
 "frames": [{"key": "S1", "shot": "S1", "t": 1.2, "file": ".check/shots/S1.jpg", "sha": "<16 hex>", "m": {…}}],
 "motion": [{…, "sha": "<16 hex>"}]}
```

Quy tắc:

- **Đọc**: lấy tệp của chế độ dự kiến. Nếu không có, lấy `frames.json` cũ khi `mode` của nó thuộc chế độ đó.
- **Dùng lại một khung**: shot không đổi, và `sha` trùng với ảnh trên đĩa. Khung không có `sha` (tệp cũ) thì được tin.
- **Ghi**: chỉ khi chế độ thực vẽ thuộc chế độ dự kiến. Ghi tệp của chế độ đó và xoá `frames.json` cũ nếu còn.

## Bản sao ảnh theo chế độ: `.check/shots/.mode-<video|still>/`

Cùng đường dẫn tương đối như trong `.check/shots/` (vd. `.mode-video/S3.jpg`, `.mode-video/motion/S3~1.jpg`), chép mỗi lần ghi số đo gốc của chế độ đó.

## Nhãn: `.check/labels.json` (thêm khoá)

- `label_base`: khoá gốc không có chế độ và `frames_gen`; nhãn của shot có mã trùng được giữ khi khoá này trùng.
