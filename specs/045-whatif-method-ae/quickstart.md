# Quickstart: kiểm tra 045

Chạy trong worktree `/home/thinhmt/claude-Utube-045`. Phim nằm ngoài git, nên những bài cần phim dùng `--dir` trỏ về `/home/thinhmt/claude-Utube/films/...` hoặc liên kết `films/`.

## 1. Thước đo khớp bảng của người dùng (SC-002)
```
sh bin/studio qc motion /home/thinhmt/claude-Utube/films/whatif-draw-real/whatif-draw-real.mp4 \
   --shots /home/thinhmt/claude-Utube/films/whatif-draw-real/episode/timeline.json
```
Kỳ vọng: `mean 4.41`, `still 1.9%`, `shot median 3.17`, `weak 2/44`, mỗi số lệch ≤ 0.02. Làm lại với `whatif-snowed-in` v3, kỳ vọng khoảng 4.35 / 0 % / 3.37 / 1 trên 48.

## 2. Test tự động
```
sh tests/run.sh && sh tests/filmcheck/run.sh && sh tests/ae/run.sh && sh tests/ui/run.sh && sh tests/learn/run.sh \
  && sh tests/blender/run.sh
```
Các bài mới cần đạt:
- `test_motionmeter`: video ffmpeg tổng hợp có số đã biết, ngưỡng biên (4.0 thì trượt, 4.01 thì đạt), miễn
- `test_board`: trạng thái, chặn voice và draft, fingerprint, ghi chú
- `test_board_seeded`: phim thử cài lỗi (SC-003, SC-004), xem mục 3
- `test_soundrules` và `test_soundmix.test_voice_margin_report`: +4–6 khung, no_gap, biên 3 dB (tín hiệu tổng hợp)
- `tests/ae/test_campath.py`: Python và ES3 cùng số từng khung, float tất định, overscan của plate Blender
- `test_camblock_new`, `tests/learn/test_camlib_runin.py`: khối camera mới, đo run-in và follow
- `test_worldcheck`, `tests/blender/test_local.py`: luật thế giới Blender, plate động
- `test_motionkit`: khoá sinh ra
- `tests/ui/test_board_api.py`

Bài phim cũ (SC-008): khối camera không có trường mới thì khoá sinh ra trùng bản ghi trước.

## 3. Board trên một phim AE thử (US1)
```
sh bin/studio board build <phim> && sh bin/studio board check <phim>
sh bin/studio voice make <phim>        # kỳ vọng: mã 2 "Board chưa duyệt"
```
Claude ghi kết quả cho từng mục rồi chạy `board send`. Lệnh này chặn khi còn lỗi chặn. Duyệt trên app xong thì `voice make` chạy được. Mỗi ảnh mất ≤ 15 s (SC-004). Sửa `ae/S3.jsx` thì `board build` chỉ dựng lại S3.

Bộ thử SC-003/SC-004 (Board seeded film): `tests/filmcheck/fixtures/board_seeded/` là phim 8 shot (5 AE, 3 Blender) có 12 lỗi cài sẵn thuộc 9 mục, danh sách ở `expected.json`.
- 7 lỗi xưởng tự đo (cỡ và góc lặp lại ×2, nhiều chữ, vật lơ lửng, ít đồ vật, hai đèn không nguồn). `test_board_seeded` dựng với bộ máy giả và kiểm cả 7 bị bắt, S5 sạch không báo nhầm, tỉ lệ tiền cảnh mờ 1/3, `board send` bị chặn, và thời gian dựng mỗi shot ≤ 15 s.
- 5 lỗi chỉ thấy trên ảnh thật (phối cảnh, mặt bị che, hướng đi ngược giữa S6 và S7, nhân vật lạ, nền phẳng). Cách làm: dựng phim thử bằng AE và Blender thật theo cột `seeded`, chạy `board build`, Claude soi ảnh và ghi `board check`. Đếm lỗi bắt được trên 12. Cần ≥ 11 (≥ 90 %).
- Kết quả 2026-12-01: phần tự động bắt 7/7. Phần soi ảnh chưa chạy vì cần AE và Blender thật.

## 4. Cổng chuyển động trên Animatic (US4)
```
sh bin/studio ae draft <phim> && sh bin/studio animatic motion <phim>
```
Nếu trượt thì gửi duyệt Animatic bị từ chối và in gợi ý theo shot. `qc except <phim> '*' motion "…"` (người dùng) cho qua. Ở tầng 4, `qc <phim>` chặn khi master trượt.

## 5. Máy quay và tất định (US2, SC-005, SC-006)
`camera suggest` cho ra phương án có `float` và `run-in` (`source: user-rule`). Sau khi `ae render` hai lần, so khung: `ffmpeg -i a.mp4 -i b.mp4 -lavfi psnr` phải cho `inf`. `qc camera` không báo lộ mép, kể cả với shot Blender có float.

## 6. Âm thanh (US5, SC-007)
`sound plan` rồi `sound mix` rồi `sound check`. Kỳ vọng: 100 % cue neo từ nằm 4–6 khung sau từ, `mix_report.low` rỗng.

## 7. Phim AE đầy đủ (SC-001)
Một phim ≥ 20 shot theo luồng mới phải đạt cả bốn ngưỡng ở tầng 4, không cần miễn. Đây là bài chạy thật: render GPU, tốn thời gian, chạy khi người dùng đồng ý.

## Kết quả đo SC-002 (2026-12-01, T029)

Luật lấy theo hai video người dùng chọn làm mốc (snowed-in v3: 4,35 · 0 % · 3,37 · 1/48; draw-real v2: 4,41 · 2 % · 3,17 · 2/44 · −14,4 LUFS · −1,39 dBTP): trung bình > 4 · đứng yên ≤ 2 % · trung vị theo shot ≥ 3 · shot yếu ≤ 5 % · master −14 ± 1 LUFS và đỉnh ≤ −1 dBTP. Đo bằng `sh bin/studio qc motion <video> --shots <timeline.json>`:

| Tệp | Trung bình | Đứng yên | Trung vị | Shot yếu | Độ to · đỉnh | Kết quả |
|---|---|---|---|---|---|---|
| draw-real v2 (`whatif-draw-real.mp4`, 09:50) | 4,41 | 1,9 % | 3,17 | 2/44 | −14,4 · −1,4 | đạt cả 5, đúng bảng |
| draw-real (`out/draw-real-final.mp4`, 15:41) | 4,38 | 2,2 % ✗ | 3,09 | 2/44 | −14,4 · −1,4 | trượt khung đứng yên |
| snowed-in (`out/snowed-in-final.mp4`, 15:45) | 4,09 | 0,2 % | 2,88 ✗ | 1/48 | −14,3 · −1,4 | trượt trung vị |

Không còn tệp snowed-in v3 nào trên máy (mọi bản snowed-in hiện có đo ra khoảng 4,08 / 2,87). Ngưỡng nằm ở `THRESHOLDS` trong `tools/filmcheck/motionmeter.py`.

## Đối chiếu SC (2026-12-01, T055)

Test: run 87/87, filmcheck 577, ae 104, learn 161, blender 30, ui 107 đều qua. `test_browser` trượt một lần vì đọc tên tab quá sớm, chạy lại 3/3 qua.

| SC | Trạng thái | Bằng chứng |
|---|---|---|
| SC-001 | Chờ | Bài chạy thật: một phim AE ≥ 20 shot render GPU. Chạy khi người dùng đồng ý |
| SC-002 | Đạt | Mục "Kết quả đo SC-002" (draw-real v2 lệch ≤ 0,02) |
| SC-003 | Một phần | `test_board_seeded`: phần tự động bắt 7/7. 5 lỗi chỉ thấy trên ảnh cần dựng thật. Vế giảm 50 % lỗi ở Animatic chỉ đo được sau phim thật |
| SC-004 | Đạt (bộ máy giả) | ≤ 15 s mỗi shot, và chỉ dựng lại shot đổi (`test_board`) |
| SC-005 | Đạt ở mức khoá | Python và ES3 cùng số từng khung, seed từ tên phim và shot (`test_campath`, `test_motionkit`). So khung hai lần render thuộc SC-001 |
| SC-006 | Đạt ở mức tính trước | `camsuggest.exposed`, `CU.camInside`, overscan plate (`test_camblock_new`, `test_campath`). Bản render thật thuộc SC-001 |
| SC-007 | Đạt trên tín hiệu tổng hợp | `test_soundrules`, `test_soundmix.test_voice_margin_report`. Phim thật dùng `sound check` |
| SC-008 | Đạt | `tests/ae/fixtures/legacy_cam_keys.json` trùng khoá |

## Sau khi rebase lên main (2026-12-03)

Nhánh rebase lên `main` 15bdb85 (đã có 043–051). Vì 043 đổi `shot_plan.<S>.angle` thành hướng máy đã chọn (object), luật "trùng cỡ và góc" của Board giờ đọc độ cao máy từ `angle.height` (043) hoặc `cam_height`. Phim thử `board_seeded` và `test_board` đổi sang `cam_height`.

Test: run 87/87, filmcheck 608 + 23, ui 111 + 44, render 5, learn 164, ae 105, blender 30, remotion 83: đều qua.

SC-001 và vế ảnh thật của SC-003 vẫn **chờ**: cần một phim AE + Blender dựng thật (AE trên Windows, render GPU, giọng ElevenLabs tốn credit). Chỉ chạy khi người dùng đồng ý.
