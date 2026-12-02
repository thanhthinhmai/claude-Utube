# Contract: lệnh và dòng báo (050)

## `sh bin/studio remotion render <phim> [--fresh] [--scale S] [--no-mix]`

Các cờ không đổi. Dòng đầu của bước vẽ là một trong ba dạng:

```
render: reusing <phim>-raw.mp4: 0 shots to draw            # US1: không vẽ gì
render: reusing <phim>-raw.mp4: 3 shots to draw (S12, S40, S41)   # vẽ theo shot rồi ghép
render: 49 parts, 49 to draw, renderer gpu (full: <why_full>)     # như cũ, kèm lý do
```

Dòng tiếng, áp dụng cho cả render và fix:

```
sound: reused (key 3fa1…)        |        sound: rendered (key 3fa1…, 512 s)
```

- Mã thoát giữ nguyên: 0 là đạt, 1 khi có hình đen, 3 khi rơi về dựng bằng phần mềm (specs/044), lỗi theo `RmError`.
- Khi dùng lại toàn bộ hay một phần, `renderer` của hồ sơ là `gpu`, vì video thô cũ đã là bản GPU. Shot vẽ mới vẫn dừng ở mã 3 nếu rơi về phần mềm.

## `sh bin/studio remotion fix <phim> [S…] [--no-mix]`

- Không đổi cờ.
- Thêm dòng `sound: reused|rendered`.

## `python tools/remotion/wi/motiongrid.py <slug> [S…] [--video V] [--step N] [--range a:b]`

- Đối số giữ nguyên, tệp ra giữ nguyên (`out/motion/<shot>.jpg`, `range-a-b.jpg`).
- Thêm dòng cuối: `motiongrid: <n> frames, <m> sheets, <s> s`.

## `sh bin/studio qc shots <phim> [--full]`

- Thêm cờ `--full`: đo lại cả phim.
- Phim không phải Remotion: chạy như cũ, bỏ qua `--full`.
- Dòng thêm khi chạy tăng dần: `  incremental: 6 shots redrawn (S11–S13, S39–S41), 234 reused`.
- `measures.incremental` trong kết quả tầng: `{"redrawn": [...], "reused": 234}`, hoặc vắng khi đo đầy đủ.
