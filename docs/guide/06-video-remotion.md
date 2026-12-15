# Video Remotion

Phim Remotion gồm những tệp nào, các lệnh dựng và sửa, cách dùng template, và 8 bước của một tập What If.

## Remotion là gì trong xưởng

Remotion vẽ phim bằng React: **mỗi shot là một component**, một hàm thuần theo thời gian `t`. Xưởng có bộ dựng chung ở `tools/remotion/kit/` (nhân vật, phòng, máy quay, hiệu ứng). Remotion chỉ lo hình; kịch bản, giọng, tiếng và gói đăng là các bước sẵn có của xưởng.

Cài một lần: `sh bin/studio deps remotion`.

## Tệp của một phim

```
films/<phim>/
  film.json            {"engine": "remotion", "slug", "fps", "method": "whatif", "template"}
  episode/
    episode.json       tiêu đề, kịch bản, chương, shot, âm thanh
    shots.tsx          mỗi shot một component (S1, S2, …)
    index.tsx          look chung: màu, chữ
    parts.tsx          phần vẽ riêng của phim (bối cảnh, đạo cụ)
    kinds.tsx          (tuỳ phim) máy quay Move, kiểu shot wide / cu / med
    inserts.tsx        (tuỳ phim) cảnh chèn: macro, sơ đồ, qua vai, góc thấp
    timeline.json      mốc đầu và cuối mỗi shot
    words.json         mốc thời gian từng từ của giọng đọc
  public/              voice.wav, music.wav, sfx.wav
  out/                 <slug>-raw.mp4, <slug>-final.mp4, ảnh storyboard, báo cáo
```

## Các lệnh chính

| Lệnh | Làm gì |
|---|---|
| `sh bin/studio remotion new <phim> --whatif` | Mở phim What If mới |
| `sh bin/studio remotion new <phim> --template <tên>` | Mở phim mới từ template |
| `sh bin/studio remotion build <phim>` | Kiểm kiểu và đóng gói code |
| `sh bin/studio remotion render <phim> --no-mix` | Bản nháp hình, không trộn tiếng |
| `sh bin/studio remotion render <phim>` | Bản cuối: dựng, trộn, chuẩn −14 LUFS |
| `sh bin/studio remotion fix <phim> S20,S25` | Chỉ dựng lại các shot đó rồi ghép theo khung |
| `sh bin/studio remotion selfcheck <phim>` | Bảng tự soi 11 điểm mỗi shot |
| `sh bin/studio remotion holds <phim>` | Tìm shot đứng yên quá 3 s |
| `sh bin/studio remotion wi <phim> <bước>` | Các bước What If: `voice`, `plan`, `stills`, `board`, `music`, `sfx`, `mixcheck`, `motiongrid` |
| `sh bin/studio remotion template save <phim> <tên>` | Lưu phim làm template |

**Dựng ít nhất có thể.** `render` tự giữ những shot không đổi và chỉ vẽ lại shot đã sửa. Khi kiểm bản nháp: gom mọi chỗ cần sửa vào **một** lần `fix`, rồi mới `render` bản cuối. Mỗi lần dựng lại cả tập 9 phút mất khoảng 30 phút trên GPU.

## Template

Template là khuôn của một phim đã làm tốt: look (`index.tsx`), phần vẽ riêng (`parts.tsx`), máy quay và kiểu shot (`kinds.tsx`, `inserts.tsx`), giọng, khoảng nghỉ, bộ âm thanh, khung chương. Template không mang kịch bản, shot hay tiếng của phim cũ.

- Xem danh sách: `sh bin/studio remotion template list`, hoặc trang **My styles** của app.
- Mở phim từ template: nói với Claude "làm … theo template bunker-days", hoặc dùng `remotion new --template`.
- Lưu một phim làm template: `sh bin/studio remotion template save <phim> <tên>` (thêm `--force` để cập nhật).

## Máy quay 3D: dựng máy trước

Phim mở từ template đã chuyển sang máy 3D (như `bright-life`) có máy quay 3D bật sẵn, ở dòng `withCam(…)` trong `episode/index.tsx`. Phòng được quay bằng một máy đứng trong phòng, theo mét:
- vật gần trượt nhanh hơn vật xa, người to dần khi máy lại gần, chân luôn chạm sàn;
- người xoay theo góc máy (chính diện, 3/4, nghiêng, lưng), có bóng đổ trên sàn và mặt sáng, mặt tối theo đèn chính.

Thứ tự làm:
1. Đặt bối cảnh và người theo mét.
2. Vẽ đường máy cho cả cảnh: vài điểm khoá; mỗi shot là một đoạn trên đường đó.
3. Duyệt bằng bảng 4 ô (sơ đồ từ trên, bố cục 3D, phim, dòng thời gian).
4. Đặt diễn xuất.
5. Dựng.

| Lệnh | Làm gì |
|---|---|
| `sh bin/studio remotion camboard <phim>` | Bảng 4 ô, ra `out/camboard.mp4`; `--stills S1,S5` ra ảnh từng shot |
| `sh bin/studio remotion camcheck <phim>` | Bắt máy đi vào tường, viền trống, đi lùi giữa hai điểm khoá, giật, lượn quá 30° quanh người, phòng xoay quá giới hạn, người lật trước–sau quá một lần |

- Shot chỉ có khung 2D (nhìn vào một điểm, zoom) thì máy tự động biến khung đó thành một đường đi ngang, tiến nhẹ, êm. Cỡ đường đi tính theo độ sâu của phòng.
- `auto: false` tắt máy tự động. `volume: false` tắt khối và bóng. Xoá cả dòng `withCam` thì phim về máy 2D cũ, hình ra y hệt trước.
- Vì người là thẻ phẳng, máy chỉ lượn quanh một người tối đa khoảng 30° trong một shot. Cần góc khác thì cắt sang shot mới.

## 8 bước của một tập What If

Tập What If đi theo template 8 bước. Tri thức nằm ở `tools/remotion/refs/` (công thức, look, kit, âm thanh, bẫy).

1. **Script**: chốt năng lực, luật, 3 màn demo tăng dần, một cú ngoặt có số liệu thật và nguồn. Mặc định 15–25 s, 45–65 từ; câu nào cũng phải là một hình nhìn thấy được.
2. **Voice**: ElevenLabs, **dừng hỏi credit** trước khi đọc. Sửa khoảng nghỉ rồi đọc lại phần đã cache thì miễn phí.
3. **Shot list**: thường 9–14 shot cho tập ngắn; đoạn mở ≥ 27 cắt mỗi phút, mỗi lần cắt đổi cỡ và góc. `qc plan` phải đạt.
4. **Storyboard**: viết `shots.tsx`, dựng ảnh khung chính (`wi stills`, `wi board`).
5. **Tự soi**: chấm thật thà từng shot theo 11 điểm (đọc được, cỡ, ánh sáng, nổi khối, chiều sâu, đầy khung, phối cảnh, diễn, liền mạch, chữ, của mình). Chưa đạt thì `render` từ chối.
6. **Animate**: chuyển động từ tư thế khoá, có lấy đà, giữ nhịp, quán tính. Máy quay êm: đẩy chậm tối đa khoảng 8–15 %, trôi nhẹ; chuyển động chính đến từ hành động trong khung, không từ máy rung.
7. **Sound**: mỗi hành động thấy được một tiếng, có nền, có nhạc theo tâm trạng. **Dừng hỏi credit** trước khi tạo tiếng và nhạc.
8. **Master và giao**: −14 LUFS, đỉnh dưới −1 dBTP, `qc`, gói đăng, đưa lên app.

Tập dài hơn 60 giây là **một phim nhiều chương**. Bài [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md) đi qua từng bước với số liệu thật.

## Đọc tiếp

- [Làm một video](05-lam-mot-video.md)
- [Quy trình một tập dài như thousand-days](07-quy-trinh-thousand-days.md)
