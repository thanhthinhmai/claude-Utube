# CLI: 048

## `sh bin/studio remotion selfcheck <phim> [--init] [--set S3 "light=fail ghi chú"] [--pass S3[,S4|all]] [--json]`

- Không cờ: in mỗi shot một dòng `S3 fail light: <ghi chú>` / `S4 stale` / `S5 pass`; mã 0 khi mọi shot pass, 1 khi không.
- `--init`: tạo/cập nhật `selfcheck.json` theo timeline và dấu hiện tại (xem data-model); in các shot cần soi.
- `--pass S3,S4` hoặc `--pass all`: đặt cả 11 điểm của các shot đó là `pass` (chỉ shot có `sig` khớp; shot cũ phải `--init` trước).
- `--set S3 "light=fail ghi chú"` (lặp được): đặt một điểm, phần sau dấu cách đầu tiên là ghi chú.
- Phim không có `method: "whatif"`: in "not a What If film" và mã 0.
- Mã: 0 đạt · 1 chưa đạt · 2 sai đầu vào.

## Chặn
- `remotion render <phim>`, `remotion wi <phim> master …`: phim whatif, mọi shot phải pass → nếu không, mã 1: `self-check not passed: S2 stale, S4 fail light → sh bin/studio remotion selfcheck <phim>`.
- `remotion fix <phim> S3,S4`: chỉ các shot nêu tên phải pass.

## `remotion new <phim> --whatif`
- Như `new`, thêm `"method": "whatif"` vào `film.json`.
