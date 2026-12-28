# Contract: dựng Blender cho việc của app

## Trong việc (qua proxy, khoá của việc)

| Gọi | Trả |
|---|---|
| `GET /internal/draw/status` | `{ready, code, message, fix, version, gpu}` |
| `POST /internal/draw` `{kind, film, size, quality, items, of}` | `201 {id}`; `409` khi máy không sẵn sàng; `422` khi tên cảnh hay số đo sai, hoặc quá nhiều ảnh; `413` khi quá 4 MB |
| `GET /internal/draw/{id}` | yêu cầu như data-model, không có đường dẫn hay số tiến trình |
| `DELETE /internal/draw/{id}` | dừng |

Yêu cầu của việc khác trả `404`. Không trường nào nhận đường dẫn, lệnh hay code.

**Chỗ đặt tệp** (tương đối trong thư mục việc): việc ghi `films/<phim>/out/.draw/scenes/<cảnh>/{scene.json, sheets/*.svg}`; kết quả đọc từ thư mục `run` của yêu cầu trong chỗ làm việc của chủ xưởng. `app/<việc>/studio.txt` ở đó ghi xưởng nào sở hữu, để hai xưởng chung chỗ làm việc không xoá ảnh của nhau.

## Lệnh

`remotion stage` và `remotion plates` giữ nguyên tham số ở chat và trong việc. Trong việc in thêm `waiting for the GPU: <phim> is drawing`. Mã thoát như cũ: 3 là không có GPU, 4 là thiếu phần.

`remotion new <phim> --look stage`.

## Giao diện

- Trang việc: `Drawing 3D scenes: 10 of 49 (S26), about 4 min left` · `Waiting for the GPU: <phim>` · lỗi kèm cách sửa.
- `GET /api/v1/me` thêm `blender: {ready, message, version, gpu}` cho New film và Settings; người không phải chủ xưởng không thấy đường dẫn.
- Settings: tìm lại, chọn `blender.exe`, chọn chỗ làm việc, nút Test. Chỉ chủ xưởng.
- `GET|PUT /api/v1/admin/blender` `{exe, work}` · `POST /api/v1/admin/blender/test`: chỉ chủ xưởng; `PUT` chỉ khi worker chạy trên máy (`RUNNER=local`).
- `POST /api/v1/jobs` nhận `look: "stage"`: `422` nếu không phải Remotion hoặc chọn `renderer: remotion`; `409 blender_not_ready` khi máy chưa dùng được.
