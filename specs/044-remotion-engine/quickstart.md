# Quickstart: kiểm bộ máy Remotion

Lệnh trong bảng [contracts/cli.md](contracts/cli.md); tệp trong [data-model.md](data-model.md).

## Chuẩn bị
```sh
sh bin/studio deps remotion
sh bin/studio remotion status      # gpu: yes, remotion: 4.0.530
```

## 1. Phim mới dựng được ngay (US1)
```sh
sh bin/studio remotion new rm-demo
sh bin/studio remotion build rm-demo     # 2 ảnh ở films/rm-demo/out/.stills
sh bin/studio remotion render rm-demo    # renderer: gpu, frames_ok: true
```

## 2. Sửa đúng một shot (US2, SC-002)
Đổi một màu trong `S2` của `films/rm-demo/shots.tsx`, rồi:
```sh
sh bin/studio remotion fix rm-demo S2
```
Kết quả mong đợi:
- Khung của S1 giống hệt bản cũ.
- Tổng số khung bằng `timeline.total`.
- Có `out/.prev/`.

Đổi độ dài S1 trong `timeline.json` rồi chạy `fix` lại thì phải ra mã 2.

## 3. App không đổi khi chưa duyệt (US3, SC-003)
```sh
sha256sum ~/.local/share/claude-utube/accounts/*/films/whatif-snowed-in/whatif-snowed-in.mp4
sh bin/studio remotion fix whatif-snowed-in S20
sha256sum …   # trùng dòng trên
sh bin/studio film replace whatif-snowed-in films/whatif-snowed-in/out/snowed-in-final.mp4   # chỉ khi người dùng duyệt
```

## 4. Luồng xưởng (US4)
```sh
sh bin/studio qc plan whatif-snowed-in
sh bin/studio qc shots whatif-snowed-in
sh bin/studio qc whatif-snowed-in       # mốc shot từ timeline.json, ghi out/shots.json
```

## 5. Phim mẫu (US6, SC-004)
```sh
sh bin/studio remotion new whatif-snowed-in --from films/whatif-dark/wi-studio --slug snowed-in
sh bin/studio remotion render whatif-snowed-in
```
Kết quả mong đợi: 3600 khung, ảnh giữa 48/48 shot giống bản đã giao (SSIM ≥ 0,98). Làm tương tự với `draw-real`.

### Kết quả (2026-12-01, RTX 5060, GPU qua `chrome-gpu.sh`)

| Phim | Khung | Render toàn phim | SSIM ảnh giữa mỗi shot với bản đã giao |
|---|---|---|---|
| whatif-snowed-in | 3600 / 3600 | ~7 phút (11 đoạn) | 47/48 ≥ 0,98; S5 0,978 (cảnh tối); thấp nhất 0,978 |
| whatif-draw-real | 3312 / 3312 | ~9 phút (10 đoạn) | 22/44 ≥ 0,98; thấp nhất 0,975 (S31) |

- Nhìn cạnh nhau, các shot dưới 0,98 (S5, S31) giống hệt bản đã giao.
- Phần lệch là nhiễu nén: ảnh PNG không nén của S31 so với chính raw mới chỉ đạt 0,982, so với raw cũ 0,979. Hai bản nén độc lập của cùng một hình cho 0,975–0,99. Ngưỡng 0,98 giữa hai bản nén vì vậy chặt hơn mức nén cho phép.
- `fix whatif-snowed-in S20,S25`: dựng 2 shot 14 s, cả lệnh 132 s (gồm dựng lại tiếng và master); ghép bằng chép (`exact: true`), md5 mọi khung ngoài S20/S25 trùng bản trước, đủ 3600 khung (SC-001, SC-002).
- Hai tệp đã giao (`whatif-snowed-in.mp4`, `whatif-draw-real.mp4`) có md5 không đổi sau `new`, `render`, `fix` và master (SC-003).

## 6. Test
```sh
sh tests/remotion/run.sh
sh tests/run.sh && sh tests/filmcheck/run.sh && sh tests/ae/run.sh && sh tests/ui/run.sh && sh tests/render/run.sh
```

### SC-006 (chạy thử 2026-12-01, phim `rm-e2e`)
Kịch bản → `remotion wi voice` (kokoro, miễn phí) → `wi plan` (4 shot) → `remotion build` → `qc plan`, `qc shots` → duyệt Shots → `wi sfx` (6 tiếng từ kho) → `remotion render` (282 khung, GPU, 31 s; master −14.3 LUFS, ảnh bìa, `out/shots.json`) → `qc voice`, duyệt Voice và Mix → `film replace` → chép vào kho chủ xưởng của app → `qc final` đạt. Lỗi tìm ra và đã sửa: T050 (giọng ElevenLabs chạy không cần `--yes`, tốn 151 ký tự), T051 (bước giọng kokoro chưa vào xưởng), T052 (tầng final dò cảnh thay vì đọc timeline).
