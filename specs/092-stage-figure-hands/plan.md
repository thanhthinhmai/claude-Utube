# Implementation Plan: Nhân vật phẳng và chuyển động tay ngang kênh mẫu

**Branch**: `092-stage-figure-hands` | **Date**: 2026-12-31 | **Spec**: [spec.md](spec.md)

## Summary
Thêm bộ vẽ nhân vật thứ hai, `kit/stage2/`, bên cạnh `kit/stage/`. `stage2` có bộ giải cảnh riêng, `kit/stage/` giữ nguyên từng byte; phim chọn bằng dòng `import` trong `episode/stage/cast.ts`. Phim cũ không đổi gì. Làm clip thử trước, dừng cho chủ xưởng chấm, rồi mới làm phần còn lại.

## Technical Context
**Language/Version**: TypeScript (chạy trong Node qua esbuild), Python 3 cho lệnh
**Primary Dependencies**: như specs/086–089: fframes (tấm nhân vật), Blender EEVEE (cảnh); không thêm gói nào
**Storage**: tệp của phim (`episode/stage/`, `public/plates/stage/`)
**Testing**: `sh tests/remotion/run.sh` (unittest, `stagekit_harness.ts`)
**Target Platform**: máy chủ xưởng (Windows + WSL, GPU NVIDIA)
**Constraints**: vẽ trên GPU; hàm chỉ theo `t`; khoá cảnh của phim cũ không đổi
**Performance Goals**: thời gian mỗi khung tăng không quá 15 %

## Constitution Check
| Nguyên tắc | Kết quả |
|---|---|
| I, II | Đạt: spec trước, không còn chỗ mơ hồ |
| III | Đạt: US1 tự chạy và tự chấm được |
| IV | Đạt: số đo ngón tay và byte SVG có test; hình do chủ xưởng xem |
| V | Có trả giá, xem Complexity Tracking |
| VI | Đạt: không đụng `lib/` |
| VII | Đạt: vẫn là hình phẳng do code phim vẽ, cảnh do Blender dựng; không thêm bộ máy |
| Bản quyền | Đạt: chỉ học cách vẽ; clip so sánh nằm ngoài git |

## Thiết kế
### Chọn kiểu
- `episode/stage/cast.ts` viết `from '../../../engine/stage2'` → kiểu mới. `stagebuild.mjs` đọc dòng đó để biết `studio-kit` trỏ vào thư mục nào, và từ chối phim trộn hai kiểu trong `episode/stage/`.
- `stage2/index.tsx` xuất lại mọi thứ của `stage` trừ phần thay (`hand`, `arm`, `figure`, `head`, tóc, áo, `REST`, các hàm tay) và `Solver` riêng.
- `stage2/scene.ts` là bản chép của `stage/scene.ts` rồi sửa. Không thêm gì vào bản cũ: `stage_sheets` và `bundle_key` tính cả tệp đó.
- `film.kit_files` bỏ `stage2` ra như `stage`; `stageshots.kit_key` tính `stage2` chỉ cho phim dùng nó. Shot vẫn `import { Stage }` từ `engine/stage`.

### Bàn tay (`stage2/hand.ts`)
- Ngón cái và ba ngón. Mỗi ngón là chuỗi hai đốt có góc gập `c` (0 thẳng … 1 gập hết), độ xoè, chiều dài. Dáng tay là bộ số, không phải bộ điểm.
- Mặt tay là số `turn` từ −1 (lưng) đến 1 (lòng). Vị trí gốc ngón, thứ tự lớp và nếp suy ra từ `turn`; quanh 0 bàn tay hẹp lại, nhìn nghiêng.
- Ngón gập về phía người xem thì vẽ trước lòng tay, gập ra sau thì khuất: thứ tự lớp đổi lúc đốt đầu ngắn nhất, nên không giật.
- Đổi dáng: bộ giải tính trước dáng số của mọi khung, đổi giữa chừng thì đi từ dáng đang có. Mở: cái 0,00–0,55, út 0,15–0,75, giữa 0,25–0,90, trỏ 0,40–1,00. Nắm: trỏ, giữa, út rồi cái. Cả động tác 9 khung ở 25 khung/giây (0,36 giây).
- Giữ đủ tên dáng của bộ cũ (`rest fist open point cap hold wrap pinch plate under sticks`), tất cả là dáng số nên cầm và buông cũng nối được, để cảnh không phải viết lại.

### Cánh tay (`stage2/arm.ts`)
- Hai ống bọc riêng, mỗi ống có viền. Ống trước đè lên ống sau ở khuỷu; bên trong khuỷu có hai nếp gấp dài theo độ gập.
- Bo tay áo là khối riêng, gân dọc, rộng hơn cổ tay. Kiểu áo quyết định ống tay: có bo, xắn, sơ mi, vest.
- Xương, `ik`, `falls`, `glideElbow` giữ nguyên, nên `stagecheck` đo như trước.

### Thân theo tay (một lượt tính trước trong `stage2/scene.ts`)
- Từ đường đi của hai tay qua các khung: vai đi trước (tới 9 đơn vị), thân nghiêng tới 4°, đầu nghiêng ngược nhẹ, trễ hơn 2 khung. `Pose.still` hoặc `follow: 0` thì tắt.
- Tay có đồ hoặc chạm điểm trong bối cảnh vẫn tới đúng chỗ: lượt này chạy trước lượt khuỷu.

### Người (`stage2/people.ts`)
- `Who` thêm `build` (`slim regular broad round`), `cut` (kiểu áo), `sleeve`, `idle` (dáng tay nghỉ), `mood` (mí, mày, miệng mặc định), `extras` (bút túi áo, thẻ, đồng hồ, khăn lau…).
- Đầu: vệt bóng ở góc trên trái, mí nặng phủ nửa mắt, mắt to 0,28 đầu, má nhạt. Tóc có viền trong, dải sáng, chân tóc.

## Project Structure
```text
tools/remotion/kit/stage2/{hand,arm,figure,people,head,acts,scene}.ts, index.tsx, sheets.tsx
tools/remotion/svg/stagebuild.mjs          # chọn thư mục theo cast.ts
tools/remotion/film.py, stageshots.py      # khoá và nhận dạng theo kiểu
tools/remotion/stagecheck.py               # phép soi fingers
tools/remotion/template-stage/             # US2: đổi sang stage2
tests/remotion/test_stage2.py
films/thu-tay/                             # clip thử, ngoài git
```

## Thứ tự
1. Ghi mã SVG của phim cũ làm mốc.
2. Tay và cánh tay, soi bằng bảng dáng và dải khung.
3. Người Nam và Khải, soi bằng bảng và hình bóng.
4. Ảnh tĩnh của sảnh cạnh mẫu trước, rồi clip trung cảnh có một lúc cận tay chỉ, soi từng khung, ghép cạnh mẫu, gửi chủ xưởng. **Cửa.**
5. US2, US3 sau khi đạt.

## Complexity Tracking
| Vi phạm | Vì sao cần | Cách đơn giản hơn bị loại vì |
|---|---|---|
| Hai bộ vẽ và hai bộ giải cảnh cùng tồn tại | FR-009: phim cũ giữ nguyên hình và duyệt | Sửa bất cứ tệp nào trong `kit/stage/` làm bảng nhân vật đã duyệt của phim cũ hết hạn |
