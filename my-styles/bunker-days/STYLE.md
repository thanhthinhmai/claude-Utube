# Template Remotion: bunker-days

Lưu từ phim `thousand-days` ngày 2026-12-04. Cách làm: `whatif`, tập dài 16 chương.

Mở phim mới từ template này:

```bash
sh bin/studio remotion new <phim> --template bunker-days
```

Phim mới có sẵn phần vẽ riêng, look, giọng, khoảng lặng, nhạc theo tâm trạng và khung chương của phim gốc; chưa có kịch bản, shot, giọng đã đọc hay nhạc đã dựng. Look trong `episode/index.tsx` (màu, khung, chip tên năng lực) là của phim gốc: đổi theo đề mới ở bước Storyboard.

## Phần vẽ riêng (40)

| Tên | Loại | Thấy ở shot (phim gốc) |
|---|---|---|
| `BD` | hằng (màu, toạ độ) |  |
| `BUNKER` | hằng (màu, toạ độ) |  |
| `GEAR` | hằng (màu, toạ độ) |  |
| `NAMES` | hằng (màu, toạ độ) |  |
| `PIM_K` | hằng (màu, toạ độ) |  |
| `mood` | hàm phụ |  |
| `GearOn` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `Person` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `ShelterCrowd` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `WorryRings` | hình (bối cảnh, đạo cụ, hiệu ứng) | S2 |
| `ShoutArcs` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `Zzz` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `Tears` | hình (bối cảnh, đạo cụ, hiệu ứng) | S2 |
| `RingFlash` | hình (bối cảnh, đạo cụ, hiệu ứng) | S2 |
| `headAt` | hàm phụ |  |
| `BunkerShell` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `CageLamp` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `cageLight` | hàm phụ |  |
| `Blackout` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `DarkSight` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `DORM` | hằng (màu, toạ độ) |  |
| `bunkSit` | hàm phụ |  |
| `Dorm` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `CANTEEN` | hằng (màu, toạ độ) |  |
| `canteenRow` | hàm phụ |  |
| `canteenFeet` | hàm phụ |  |
| `CANTEEN_TABLES` | hằng (màu, toạ độ) |  |
| `CanteenTable` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `Canteen` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `STORE` | hằng (màu, toạ độ) |  |
| `Storeroom` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `CONTROL` | hằng (màu, toạ độ) |  |
| `controlFeet` | hàm phụ |  |
| `ControlRoom` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `HATCH` | hằng (màu, toạ độ) |  |
| `hatchFeet` | hàm phụ |  |
| `Surface` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `Stage` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `kidLook` | xuất lại từ kit |  |
| `standAt` | xuất lại từ kit |  |

## Tệp trợ giúp (2)

Máy quay, kiểu shot, cảnh chèn của phim gốc (`episode/`), chép nguyên vào phim mới. Shot gọi chúng trong `shots.tsx`.

| Tệp | Xuất |
|---|---|
| `inserts.tsx` | `Item`, `macro`, `Sch`, `sch`, `High`, `high`, `Ots`, `ots`, `Low`, `low` |
| `kinds.tsx` | `P`, `at`, `headPose`, `push`, `feet`, `SoftSet`, `Hand`, `Stick`, `num`, `Beam`, `Mv`, `Move`, `Who`, `Fig`, `Act`, `act`, `DayClock`, `ClockWall`, `DoorO`, `DoorSet`, `SetName`, `SetO`, `SoF`, `SetBg`, `footAt`, `Actor`, `CrowdMode`, `WideO`, `wide`, `MedO`, `med`, `CuO`, `cu`, `ClockO`, `clockShot`, `title` |

## Thiết lập

- Giọng: ? eleven_multilingual_v2 `Jdyb0NPCE9xjprj8JvP0`
- Nhạc theo tâm trạng: climax, curious, dark, fun
- Khung chương: 16 chương (nhịp, tên, tâm trạng; không có giờ)

## Ảnh xem trước

![S1: GearOn, Person, ShelterCrowd, ShoutArcs, Zzz, Dorm, CanteenTable, Canteen, Storeroom, ControlRoom, Surface, wide](remotion/preview/S1.jpg)  
S1: GearOn, Person, ShelterCrowd, ShoutArcs, Zzz, Dorm, CanteenTable, Canteen, Storeroom, ControlRoom, Surface, wide
![S2: WorryRings, Tears, RingFlash, clockShot, cu](remotion/preview/S2.jpg)  
S2: WorryRings, Tears, RingFlash, clockShot, cu
![S3: med](remotion/preview/S3.jpg)  
S3: med
![S4: macro](remotion/preview/S4.jpg)  
S4: macro
![S5: high](remotion/preview/S5.jpg)  
S5: high
![S8: sch](remotion/preview/S8.jpg)  
S8: sch
![S13: title](remotion/preview/S13.jpg)  
S13: title
![S15: low](remotion/preview/S15.jpg)  
S15: low
![S28: ots](remotion/preview/S28.jpg)  
S28: ots
![S187: DayClock, footAt](remotion/preview/S187.jpg)  
S187: DayClock, footAt
