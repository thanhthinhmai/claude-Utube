# Hợp đồng `engine/stage2`

```ts
import { stage, act, hands, point, grasp } from '../../../engine/stage2';
type Finger = { curl: number; spread: number; len: number };          // curl 0 thẳng … 1 gập
type HandShape = { thumb: Finger; f: [Finger, Finger, Finger]; turn: number };   // turn −1 lưng … 1 lòng
hand(x, y, ang, kind, flip, skin, { was?, k?, split?, turn? }): { back: string; front: string }
arm(s, t, who, { …như stage }): ArmOut                                // như stage, nên stagecheck không đổi
type Who2 = Who & { build?; cut?; sleeve?; idle?; mood?; extras? }
```
- Tên dáng tay, lớp (`legs body head armL handL armR handR`), khớp và đơn vị giữ như `stage`.
- `scene.json` thêm `fingers` cho mỗi tay (vị trí đầu ngón so với cổ tay) chỉ khi dùng `stage2`; phép soi `fingers` đọc nó.
- Lỗi `fingers`: một đầu ngón đi quá 12 đơn vị giữa hai khung; mọi ngón bắt đầu cùng một khung.
