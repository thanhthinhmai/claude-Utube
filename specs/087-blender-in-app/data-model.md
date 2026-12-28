# Data model

## Yêu cầu dựng: `$STUDIO_DATA/blender/draws/<mã>.json`

| Trường | Ý nghĩa |
|---|---|
| `id` | `draw-<ngày giờ>-<16 ký tự ngẫu nhiên>` |
| `job`, `film` | việc đã xin và phim của nó; `job` lấy từ khoá của việc, không từ nội dung gửi lên |
| `kind` | `stage` (086) hoặc `plates` (085) |
| `quality` | `draft` hoặc `full` |
| `items` | `[{id, place, variant, frames: [số khung]}]`, 1–300 cảnh, tối đa 30 000 ảnh; xong thì chỉ giữ `id` và `key`; tên theo `S<n>[a-z]?` hoặc mã góc của 085 |
| `state` | xem dưới |
| `progress` | `{item, frame, frames, done, total, left_s}` |
| `waiting` | `{ahead, for}`: đang chờ bao nhiêu lượt, phim nào giữ GPU |
| `error` | `{code, item, message, fix}` |

**Trạng thái**: `queued → drawing → done | failed | stopped`. Từ `drawing` về `queued` khi nhường GPU. `failed` và `stopped` là cuối; chạy tiếp là một yêu cầu mới, dùng khung còn lại.

**Mã lỗi**: `no_blender`, `no_gpu`, `not_here` (máy hoặc xưởng không hỗ trợ), `no_space`, `memory`, `unsafe_set`, `script`, `timeout`, `stopped`.

## Khoá GPU: `<win_dir>/lock` và `<win_dir>/queue/<thứ tự>.json`

`{film, who: "app"|"chat", token, at}`. Còn sống khi tệp được chạm trong 30 giây. `token` ngẫu nhiên thay cho số tiến trình; bước con nhận `token` qua môi trường.

## `film.json`

`"look": "stage"`: phim kiểu nhân vật phẳng trong bối cảnh 3D. Vắng thì như cũ; phim đã có `episode/stage/` mà vắng trường này vẫn dựng được.
