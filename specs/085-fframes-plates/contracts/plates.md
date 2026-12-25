# Contracts

## Tệp trong phim
```
films/<phim>/blender/sets/<bối cảnh>.py                    code bối cảnh
films/<phim>/public/plates/<bối cảnh>/<góc>-<sha8>.jpg     nền tĩnh (.png khi cần nền trong suốt)
films/<phim>/public/plates/<bối cảnh>/<góc>-<sha8>/0000.jpg …   nền theo khung
films/<phim>/episode/plates.ts                             do lệnh ghi, không sửa tay
```
- Mã băm nằm trong tên tệp: ảnh mới không đè ảnh cũ, và bản cũ trên app không bị nhầm. Lệnh xoá ảnh không còn được `plates.ts` nhắc tới, trừ một bản trước.
- Phim nhiều chương dùng chung thư mục nền ở cấp phim.

### `episode/plates.ts`
Mỗi góc máy là **một khai báo cấp ngoài cùng**, bắt đầu ở cột 0:
```ts
export const street_wide = {"id": "street/wide", "src": ["<slug>/plates/street/wide-1a2b3c4d/0000.jpg", …], "w": 2208, "h": 1242, "over": 1.15, "from": 0,
  "cams": [{"loc": [x, y, z], "R": [[…], […], […]], "F": 1440}, …], "sha": "1a2b3c4d…"};   // sha: mã nội dung ảnh
```
Cơ chế băm theo khai báo (`film.helpers`, `_reach`) nhờ vậy tự biết shot và bảng Design nào dùng góc máy nào. Phần sau dấu `=` là JSON đúng chuẩn, để Python đọc được mà không cần Node. Số được làm tròn 6 chữ số để băm ổn định. `src` có sẵn `<slug>/` để đưa thẳng vào `staticFile`; `plates.py` giữ phép đổi duy nhất từ `href` ra tệp trên đĩa (`<slug>/x` → `films/<phim>/public/x`).

- `sha` là mã SHA-256 của nội dung ảnh; nền theo khung là mã của danh sách mã từng ảnh, theo thứ tự. Đuôi `<sha8>` trong tên tệp là 8 ký tự đầu của nó.
- Tên khai báo là id đổi `/`, `.`, `-` thành `_`. Hai góc máy ra cùng một tên thì lệnh dừng, mã 2.
- **Khoá dựng** (mã đầu vào) nằm riêng ở `public/plates/index.json`, để bỏ qua góc chưa đổi và cho `--status`. Tệp này không vào mã nào của shot hay duyệt.

## Script bối cảnh
```python
def views(v):                       # mọi số liệu máy nằm trong hàm này, không dựng cảnh
    v.view("wide", loc=(-5.4, -3.1, 1.25), look=(2.0, 1.6, 1.9), lens=27,
           move=dict(loc=(-3.6, -2.0, 1.4), look=(2.2, 1.6, 1.8), ease="inout"), focus=6.5, fstop=2.0, shots=["S01"])   # theo khung: dài bằng đồng hồ của S01
    v.view("door", loc=(0.2, -4.0, 1.5), look=(0, 2, 1.4), lens=40)            # tĩnh

def build(k, variant=None):         # dựng cảnh một lần cho mọi góc máy
    k.exposure = 0.2; k.sky([(0, "#…"), …], 1.0); k.box(…)
```
- Không `import`, như script Blender hiện có. Bộ dựng cho sẵn `k.math` và `k.rng(seed)` (ngẫu nhiên có hạt giống cố định).
- Mỗi góc: `loc`, `look`, `lens`, tuỳ chọn `move` (`loc`, `look`, `ease`: `linear` hoặc `inout`), `focus`, `fstop`, `samples`, `over`, `alpha=True` (nền trong suốt, ảnh PNG). Cả bối cảnh: `exposure`, chỉnh màu. `views()` chạy được cả ngoài Blender, để xem trạng thái mà không mở Blender.
- `VARIANTS = ("boy", "lead")` ở cấp ngoài: một script cho nhiều không gian (phòng ngủ của demo); id thành `bedroom.lead/bed`; `v.variant` dùng được trong `views(v)`.
- Nền theo khung phải có `shots=[…]`. Chiều dài là khoảng đồng hồ rộng nhất của các shot đó trong `timeline.json`, đủ cho cả đoạn chiếu ngược.
- Khoá của một góc máy = mã băm của (phần code ngoài `views()`, số liệu của **góc đó**, chiều dài, tệp kit Blender dùng tới, cỡ, `over`, số mẫu, chỉnh màu, phiên bản Blender). Đổi một góc máy thì các góc khác giữ khoá. Số liệu máy để ngoài `views()` làm mọi góc dựng lại, nên bộ chạy báo khi `views()` đọc biến cấp ngoài.

## Ảnh
- `over`: ảnh rộng hơn khung bấy nhiêu lần quanh tâm (mặc định 1,15), để máy đẩy và lia không hở mép. `F` và toạ độ tính theo cỡ khung của phim (1920×1080 hoặc 1080×1920).
- sRGB 8 bit. Chỉnh màu (gamma 1,2 và độ đậm 0,96 của demo) khai trong kit và làm lúc xuất ảnh; ảnh trong `public/` là ảnh cuối.

## Lệnh
`sh bin/studio remotion plates <phim> [bối cảnh[/góc] …] [--status] [--force]`

| Mã | Nghĩa |
|---|---|
| 0 | xong, hoặc không có gì đổi |
| 1 | script bối cảnh lỗi, in đoạn cuối log |
| 2 | đầu vào sai (tên, góc máy, shot không có, phim bật `withCam`) |
| 3 | không có Blender, Cycles không chạy bằng GPU, hoặc đang ở trong việc của app |

`--status`: từng góc máy là mới, cũ, thiếu ảnh, hay thiếu mấy khung so với shot.

`film push <phim> --code`: đưa code, `blender/` và ảnh sang app khi phim chưa có video, cùng luật từ chối. Phim còn đang làm trong một việc của app được tìm ở thư mục của việc đó; ở đó không bao giờ chép video. Ảnh nền cũ do lần đẩy trước mang sang thì được xoá ở bản trên app.

## Bộ dựng: `tools/remotion/kit/plate.tsx`
- Nhập thẳng: `import { Plate, at } from '../../engine/plate'`. Không xuất ở `kit/index.ts`.
- Trong phim: `import * as P from './plates'` (dòng cố định, thêm góc máy không làm cũ cả phim).
- `<Plate view={P.street_wide} t={t}>…</Plate>`; `at(P.street_wide, t, x, y, z)` → `{x, y, s}`.
- `t` là đồng hồ của shot, truyền từ `ShotProps`. Nền tĩnh dùng ảnh 0. Nền theo khung dùng ảnh `round(t) - from`; ngoài khoảng thì ném lỗi nêu góc máy và `t`. `at()` với điểm nằm sau máy thì ném lỗi. Không dùng `useCurrentFrame()`: trong phim đó là khung của cả phim, trên Board là số thứ tự shot.

## Job của `studio-ff`
Mỗi clip thêm `"images": [{"name", "path"}]`, vắng thì như cũ. Chương trình nạp ảnh của clip trước khi vẽ và thả sau khi xong. Python chia clip vượt trần thành clip con; `studio-ff` không tự chia. `name` đúng từng ký tự với `href` mà Node viết ra. Ảnh không đọc được: `{"error", "image"}`, **mã 2** trước khung đầu tiên (mã 1 sẽ bị thử lại hai lần), và `ff.FFError` giữ trường `image`.
