# Contract: cảnh sân khấu

## Tệp trong phim
| Tệp | Nội dung |
|---|---|
| `films/<phim>/blender/sets/<nơi>.py` | Bối cảnh, như specs/085; thêm `props()` cho đồ cử động |
| `episode/stage/<S12>.tsx` | Một cảnh |
| `episode/stage/cast.ts` | Dàn nhân vật của phim |
| `episode/stage/ledger.json` | Chỉ những gì cố ý: nhảy giờ, nhảy nơi, đồ được cất đi |
| `public/plates/…`, `episode/plates.ts` | Do lệnh ghi, không sửa tay |

## Một cảnh
```tsx
import { act, dolly, faces, listen, merge, passed, sit, stage, walk } from '../../../engine/stage';
export default stage({
  place: 'kitchen', time: 'noon',
  cam: (t, w) => dolly(t, 3.4, { from: [0, -3.0, 1.4], to: [0, -2.4, 1.4], look: [0.2, 0, 1.2], lens: 40 }),
  props: { mug: (t, w) => passed(t, w, 1.2, ['gran', 'R'], ['lead', 'R']) },
  cast: {
    gran: (t) => merge(walk(t, { from: [1.2, 0], to: [0.4, 0] }), faces(t, [0, { mk: 'smile' }])),
    lead: (t) => act(sit([-0.4, 0]), listen(t, 'gran')),
  },
  touch: [{ who: ['gran', 'lead'], from: 2.0, to: 3.4, order: ['gran.legs', 'lead.legs', 'gran.body', '…', 'lead.handL'] }],
});
```
Mẫu chạy được cho từng luật: `tests/remotion/stagefaults.py`; danh sách hàm: `tools/remotion/kit/stage/acts.ts`.
- Đơn vị mét, giây; đồng hồ của cảnh bắt đầu từ 0. Không đọc giờ máy, không số ngẫu nhiên không hạt giống.
- `touch`: trong khoảng đó các tên trong `who` và đồ họ cầm vẽ chung một tấm theo `order`. Thiếu lớp trong `order` là lỗi; đồ đang cầm cũng là một lớp.
- Luật của nhóm: tấm chung đứng ở độ sâu của người gần máy hơn; người xa hơn được thu nhỏ đúng phối cảnh trong hình vẽ; mỗi người giữ bóng và vết chân ở chỗ đứng thật; không có đồ 3D nào nằm giữa hai người trong lúc chạm (đồ nhỏ thì vẽ phẳng vào nhóm). Khung ngay trước và sau lúc nhập/tách phải trùng vị trí, cỡ và bóng, lệch ≤ 2 px.
- Đồ có ba cách tồn tại hợp lệ: trên mặt đỡ có tên, trong tay ai đó, hoặc đang rơi/ném có đường bay. Khác ba cách này là đồ lơ lửng.

### Tay và đồ
- Đồ khai chỗ cầm ở `PROPS`: `grips` (điểm có tên), hoặc `rim: [bán kính, cao]` cho đĩa, bát: tay nắm đúng mép.
- `carry(đồ, kiểu, tay trái, tay phải)` lấy chỗ cầm từ đồ; `grasp(đồ, chỗ, bên, kiểu)` cho một tay. Kiểu tay: `rest fist open point cap hold wrap pinch sticks plate under` (`sticks`: đũa nằm dọc theo bàn tay, đồ xoay theo góc tay − 90°; bàn tay xoà tự đổi mặt lòng và mặt mu khi xoay, bốn ngón và ngón cái theo tay thật; `rest`: tay buông, nửa mở; `split: 0.07–0.2` trên tay: ngón cái, hoặc cả các ngón, đứng trước đồ bấy nhiêu mét, lòng tay ở sau, để cầm cán, đũa, miếng bánh) (`to: { from, to, k, lift: true }`: tay nhấc đồ khỏi bàn, tay và đồ lùi dần về người, tay kia vẫn ở trên bàn) (`plate`: ngón cái trên mép đĩa; `under`: lòng tay đỡ dưới mép).
- `w.at(ai, 'mouth')` là miệng thật của mặt đang quay: đồ ăn đi tới đó. Muốn ăn bánh thì bẻ một miếng rồi đưa miếng đó, không đưa cả bánh.
- Tay đặt trên bàn: điểm tới cao hơn mặt bàn ≥ 5 cm (tâm bàn tay), thấp hơn thì bàn che mất ngón và `sink` chặn. Người cạnh ghế, bàn: tấm hình xoay theo máy, nên cạnh tấm không được lọt vào đồ (`card_cut`).
- Hai người ôm nhau: tay ở phía sau của mỗi người vẽ **trước** thân người kia trong `order`.

## Nối với phim
- `shots.tsx` gọi `<Stage view={S12} t={t} />`. `t` là đồng hồ của shot như `<Plate>`: có thể bắt đầu khác 0 hoặc chạy ngược; ảnh lấy theo `t`.
- Bước Camera của cảnh sân khấu đọc thẳng `cam` trong `scene.json`. Bước Design vẽ bảng nhân vật từ `cast.ts`.
- Đồ vật giữ trạng thái qua các cảnh (`mug: 'full'`, `lid: 'on'`); cảnh chỉ khai khi đổi.

## Dữ liệu từng khung (`scene.json`)
`cam{pos, look, lens, focus}` · `figs[tên]{pos, view, scale, joints, layers}` · `props[tên]{pos, rot, by}` · `groups[]` · `events[{t, kind, at}]` · `mouth[tên]`.

## Sổ cảnh
Đầu và cuối mỗi cảnh: `place, time, light, who[], holds{tay: đồ}, props{trạng thái}, heading{tên: hướng}, worldpos{tên}`. Cùng nơi thì vị trí so bằng mét; khác nơi thì so đồ cầm, giờ, trang phục, trạng thái đồ.

## Lỗi của bộ kiểm
`hand_off` tay rời đồ · `reach` không với tới · `elbows` hai khuỷu bẻ vào trong, chạm nhau · `floating` đồ lơ lửng · `sink` tay lún vào đồ · `card_cut` hai tấm cắt nhau · `order` lớp sai · `pop` nhảy dáng · `slide` chân trượt · `face_cut`, `face_hidden` mặt bị cắt, bị che · `edge_on` lộ tấm phẳng · `cut_hold`, `cut_place`, `cut_time`, `cut_twice`, `cut_heading`, `cut_prop` lỗi qua chỗ cắt · `cut_180`, `cut_jump` như specs/043 · `speaker` sai người mở miệng · `stiff` khăn áo bay khi đứng yên.
Mỗi lỗi in: cảnh, khung đầu–cuối, ai, cái gì, cách sửa.

## Lệnh
`sh bin/studio remotion stage <phim> [S12,S13] [--check | --draft | --status] [--force]`
- `--check`: chỉ tính và kiểm, không dựng; mục tiêu dưới 60 giây cho phim 90 giây.
- `--draft`: các khung mà Animatic và Board cần, cỡ nhỏ. Không cờ: đủ khung.
- Tệp tạm xoá sau mỗi cảnh. Trước khi dựng kiểm chỗ trống của cả hai ổ.
- Mã: 0 xong · 1 cảnh lỗi hoặc bộ kiểm chặn · 2 đầu vào sai · 3 không GPU, không Blender, hoặc ở trong việc của app · 4 thiếu fframes.
- `remotion render|fix|board|part` thiếu khung **hoặc khoá cũ** thì dừng và nêu đúng lệnh `stage` cần chạy.
- Chạy đứt thì chạy lại, cảnh xong được giữ. Giữ một bản trước.
