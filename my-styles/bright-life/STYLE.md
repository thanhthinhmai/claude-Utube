# Template Remotion: bright-life

Lưu từ phim `yawn-sleep` ngày 2026-12-08. Cách làm: `whatif`, tập dài 16 chương.

Mở phim mới từ template này:

```bash
sh bin/studio remotion new <phim> --template bright-life
```

Phim mới có sẵn phần vẽ riêng, look, giọng, khoảng lặng, nhạc theo tâm trạng và khung chương của phim gốc; chưa có kịch bản, shot, giọng đã đọc hay nhạc đã dựng. Look trong `episode/index.tsx` (màu, khung, chip tên năng lực) là của phim gốc: đổi theo đề mới ở bước Storyboard.

## Phần vẽ riêng (23)

| Tên | Loại | Thấy ở shot (phim gốc) |
|---|---|---|
| `HERO` | hằng (màu, toạ độ) | S6 |
| `BOSS` | trang phục nhân vật |  |
| `MAYA` | hằng (màu, toạ độ) |  |
| `OWEN` | hằng (màu, toạ độ) |  |
| `CREW` | trang phục nhân vật | S3 |
| `P` | hình (bối cảnh, đạo cụ, hiệu ứng) | S3 |
| `Move` | hình (bối cảnh, đạo cụ, hiệu ứng) | S1 |
| `City` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `Desk` | hình (bối cảnh, đạo cụ, hiệu ứng) | S18 |
| `Panel` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `Plant` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `OFFICE` | hằng (màu, toạ độ) |  |
| `DESKS` | hằng (màu, toạ độ) |  |
| `Office` | hình (bối cảnh, đạo cụ, hiệu ứng) | S18 |
| `OfficeNear` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `atDesk` | hàm phụ |  |
| `BOSSRM` | hằng (màu, toạ độ) |  |
| `BossOffice` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `BossDesk` | hình (bối cảnh, đạo cụ, hiệu ứng) |  |
| `Cloud` | hình (bối cảnh, đạo cụ, hiệu ứng) | S3 |
| `Sun` | hình (bối cảnh, đạo cụ, hiệu ứng) | S3 |
| `Streak` | hình (bối cảnh, đạo cụ, hiệu ứng) | S3 |
| `arc` | hàm phụ |  |

## Tệp trợ giúp (4)

Máy quay, kiểu shot, cảnh chèn của phim gốc (`episode/`), chép nguyên vào phim mới. Shot gọi chúng trong `shots.tsx`.

| Tệp | Xuất |
|---|---|
| `kinds.tsx` | `BEA_K`, `BEA`, `CRANE`, `ORTIZ`, `FRIEND`, `COP`, `DRIVER`, `BARISTA`, `BANKER`, `NURSE`, `DOCTOR`, `GROOM`, `BRIDE`, `headOf`, `handR`, `handL`, `breathe`, `WxKind`, `Wx`, `Fig`, `Stack`, `LIFT`, `Lift`, `LiftButton`, `Phone`, `ROOF`, `Rooftop`, `roofRows`, `CAR`, `Carriage`, `CarLight`, `seatPose` |
| `places.tsx` | `STREET`, `Street`, `CAFE`, `Cafe`, `CafeCounter`, `LAWN`, `Lawn`, `lawnChairs`, `WARD`, `Ward`, `wardChairs`, `Tower`, `Section`, `Sky`, `HOME`, `Home`, `sofaHip`, `Window`, `BEAROOM`, `BeaRoom`, `BeaDesk`, `FlatSection` |
| `scene.tsx` | `Act`, `Who`, `Fx`, `SetFC`, `Prop`, `SetDef`, `Spec`, `actPose`, `yawnK`, `sleepK`, `YawnMouth`, `Zz`, `YawnRing`, `mk`, `flat`, `Cloud`, `Glow`, `HERO`, `Sun`, `backOut`, `basePose`, `clamp`, `easeOut`, `handR`, `lerp` |
| `sets.tsx` | `DORN`, `MUM`, `GRAN`, `BUILDER`, `CLIENT`, `THIEF`, `TALKER`, `BusExt`, `Cab`, `Mirror`, `Speedo`, `Calendar`, `Clock`, `PhoneVideo`, `Card`, `CINEMA`, `Cinema`, `cinemaSeats`, `cinemaSeat`, `Audience`, `SITE`, `Site`, `Jackhammer`, `Yard`, `Dog`, `BusStop`, `FloorShadow`, `easeIn` |

## Máy quay 3D (specs/065)

Phim mới mở từ template này có máy quay 3D bật sẵn: phòng được quay bằng một máy đứng trong phòng (đi ngang, tiến nhẹ, êm), người xoay theo máy, có bóng đổ trên sàn và mặt sáng, mặt tối theo đèn chính của bối cảnh. Dòng trong `episode/index.tsx`:

```tsx
withCam(yawnSleep, ep, { auto: true, volume: true, light: { az: 300, el: 40 } });
```

- `auto: false` tắt máy tự động (shot chỉ đi theo đường máy cảnh viết riêng ở `path` của shot); `volume: false` tắt khối và bóng; xoá cả dòng thì về máy 2D cũ, hình ra y hệt trước.
- Duyệt máy: `sh bin/studio remotion camboard <phim>` (bảng 4 ô) và `remotion camcheck <phim>` (máy trong tường, viền trống, đi lùi, giật, lượn quá 30° quanh người, phòng xoay quá giới hạn).

## Thiết lập

- Giọng: ? eleven_multilingual_v2 `Jdyb0NPCE9xjprj8JvP0`
- Nhạc theo tâm trạng: climax, curious, dark, fun
- Khung chương: 16 chương (nhịp, tên, tâm trạng; không có giờ)

## Ảnh xem trước

![S1: Move, Glow, clamp, flat](remotion/preview/S1.jpg)  
S1: Move, Glow, clamp, flat
![S2: BusExt, lerp](remotion/preview/S2.jpg)  
S2: BusExt, lerp
![S3: CREW, P, Cloud, Sun, Streak, mk](remotion/preview/S3.jpg)  
S3: CREW, P, Cloud, Sun, Streak, mk
![S6: HERO](remotion/preview/S6.jpg)  
S6: HERO
![S7: headOf](remotion/preview/S7.jpg)  
S7: headOf
![S11: Cab, DRIVER](remotion/preview/S11.jpg)  
S11: Cab, DRIVER
![S12: Speedo, easeOut](remotion/preview/S12.jpg)  
S12: Speedo, easeOut
![S16: Who, handL, handR](remotion/preview/S16.jpg)  
S16: Who, handL, handR
![S17: Calendar](remotion/preview/S17.jpg)  
S17: Calendar
![S18: Desk, Office](remotion/preview/S18.jpg)  
S18: Desk, Office
![S20: Clock](remotion/preview/S20.jpg)  
S20: Clock
![S22: easeIn](remotion/preview/S22.jpg)  
S22: easeIn

## Cảnh báo khi lưu

- 37 shots show the parts: only the first 12 are in the preview
