# CLI contract: `sh bin/studio remotion …`

`bin/studio` gọi `exec $py tools/remotion/cli.py "$@"` (theo khuôn `cmd_ae`).

## Mã thoát chung

| Mã | Nghĩa |
|---|---|
| 0 | đạt |
| 1 | kiểm không đạt (kiểu TS, khung đen, thiếu khung) |
| 2 | đầu vào sai: không phải phim remotion, shot không có, độ dài shot đổi |
| 3 | rơi về software khi cần GPU |
| 4 | thiếu phụ thuộc (`deps remotion`) |
| 5 | chờ điểm duyệt |

Phim không phải `remotion` thì báo mã 2 và chỉ ra lệnh đúng (`ae …` hay `render`).

## Lệnh

| Lệnh | Việc | Ra |
|---|---|---|
| `remotion new <phim> [--from <studio cũ> --slug <slug>]` | Không `--from`: tạo phim từ `tools/remotion/template/` (2 shot, giọng trống), dựng được ngay. Có `--from`: chuyển một tập wi-studio (R12). | `films/<phim>/film.json` … |
| `remotion status [<phim>]` | Không phim: node, gói đã ghim, GPU (`probe.mjs`), thư viện tiếng, tổng lượt dựng tháng. Có phim: đã dựng chưa, cũ so với kit hay tệp shot không, điểm duyệt đang chờ. | in dòng `key: value` |
| `remotion build <phim> [--shots S1,S2]` | `tsc --noEmit` rồi ảnh giữa mỗi shot (¼ cỡ). | `out/.stills/*.png`, `build.json` |
| `remotion render <phim> [--fresh] [--scale 1]` | Toàn phim, đoạn 300 khung, làm tiếp được. Kiểm khung đen và số khung. Chờ điểm Shots (mã 5). | `out/<slug>-raw.mp4`, `.prev/` |
| `remotion fix <phim> S20,S25 [--no-mix]` | Chỉ các shot nêu tên: dựng, ghép theo khung, kiểm `total`, giữ một bản trước, rồi `sfx`/`mixcheck`/`master --skip-render` ra tệp mới (bỏ với `--no-mix`). | raw mới, final mới, `build.json` |
| `remotion uses <phim\|--all> <hàm…>` | Shot nào dùng hàm nào của kit (quét import và gọi trong `shots.tsx`). | `phim S… hàm` |
| `remotion wi <phim> <script> [args…]` | Chạy một bước What If nguyên bản (`voice`, `plan`, `sfx`, `mixcheck`, `master`, `board`, `motiongrid`) với `cwd=.rm`. | như script gốc |

## Biến môi trường và cấu hình
- `config render software`: cho phép software (như specs/019).
- `STUDIO_JOB`: có thì `render` / `fix` ghi bộ đếm với `job`; `STUDIO_ONLINE=1` thì `where: online`.
- `ELEVENLABS_API_KEY` chỉ đọc theo tên. `remotion wi … voice` giữ cổng `--yes` của xưởng khi có giọng `el:`.

## `deps remotion`
`npm ci` trong `tools/remotion/` (bản ghim). Chép thư viện tiếng vào `$STUDIO_DATA/remotion/sfx` nếu thiếu.
