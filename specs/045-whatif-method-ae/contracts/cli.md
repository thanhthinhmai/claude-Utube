# CLI contract: 045

Mã thoát chung: 0 ok · 1 lỗi dựng hoặc chạy · 2 dữ liệu sai hoặc bị chặn bởi điểm duyệt · 3 thiếu bộ máy, GPU hoặc venv (render phần mềm thì dừng và hỏi).

## Board
```
sh bin/studio board build <film> [S3,S7]          # dựng ảnh khung chính (chỉ shot có nguồn đổi nếu không nêu)
sh bin/studio board check <film> [S#]             # máy chấm các mục đo được; in bảng 11 mục, mục nào chờ Claude
sh bin/studio board check <film> S# --item <id> (--pass | --fail "<mô tả>" [--at x,y])   # Claude ghi kết quả
sh bin/studio board status <film> [--json]        # trạng thái, số lỗi chặn/nhắc theo shot, ảnh cũ
sh bin/studio board send <film>                   # gửi duyệt; mã 2 nếu còn lỗi chặn, shot chưa chấm, ảnh cũ
sh bin/studio board note <film> S# "<chữ>" [--at x,y]   |  board reply <film> <nid> "<chữ>" [--done]
sh bin/studio point approve <film> board          # lệnh duyệt chung của điểm duyệt; chỉ người dùng (app hoặc lệnh), ghi fingerprint
sh bin/studio points <film> on|off board          # có sẵn: bật/tắt điểm
```
Chặn: `voice make` và `ae draft` thoát mã 2 kèm câu `Board chưa duyệt (sh bin/studio board status <film>)` khi điểm bật mà chưa duyệt hoặc fingerprint lệch.

## Chuyển động
```
sh bin/studio qc motion <film|video.mp4> [--shots timing.json] [--json]
    # bốn số + shot yếu + gợi ý; mã 0 đạt, 2 trượt (chỉ báo cho page/remotion: luôn 0)
sh bin/studio animatic motion <film>              # đo animatic/draft.mp4 → animatic/motion.json
sh bin/studio qc except <film> '*' motion --reason "<lý do>"   # có sẵn (tiers.add_exception): miễn cả phim, chỉ người dùng (trong việc bị từ chối)
sh bin/studio learn motion <bộ mẫu>               # bốn số mỗi video mẫu → references/<bộ>/profile/motion.json;
                                                  # learn save chép tóm tắt vào my-styles/<s>/motion.json
```
In ra (ví dụ):
```
motion  mean 4.41 (>4 ✓)  still 1.9% (≤2% ✓)  shot median 3.17 (≥3 ✓)  weak 2/44 = 4.5% (≤5% ✓)  loudness −14.4 LUFS · −1.4 dBTP ✓
weak S12 1.21  máy đứng, trong khung đứng yên 38 khung → thêm float/run-in, sống nhỏ
```
`animatic send` (review kind `animatic`) thoát mã 2 khi `motion.json` trượt hoặc cũ hơn draft, trừ khi đã có miễn.

## Máy quay
```
sh bin/studio camera suggest <film> [S#]          # có sẵn; phương án mới có thể là run-in/follow/pull, float+run-in mặc định
sh bin/studio camera float <film> S# <amp|off>    # đặt hoặc tắt lớp trôi cho shot đã chọn
sh bin/studio camera hit <film> S# <cue> shake|flash [--amp A --decay D] | camera hit <film> S# <cue> off
sh bin/studio learn camera <bộ mẫu>               # có sẵn; thêm start_speed, follow, residual_drift mỗi shot
sh bin/studio qc camera <film>                    # có sẵn; so thêm kiểu mới và float
```

## Blender
```
sh bin/studio blender check <film> [S#]           # luật thế giới → blender/check/S#.json, in vi phạm (mức)
sh bin/studio blender plate <film> S# --from S# [--fx dust,flicker,weather]   # overscan tự tính từ khối camera
```

## Âm thanh
```
sh bin/studio sound check <film>                  # neo từ 4–6 khung, báo no_gap; mix_report: từ có giọng hơn nền < 3 dB
```
`sound mix` in thêm `voice margin: N từ < 3 dB` và ghi `sound/mix_report.json`.
