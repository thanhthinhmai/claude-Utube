# Quickstart: kiểm chứng 050

Cần: ffmpeg, `tools/.venv`; phần thật cần `sh bin/studio deps remotion` và GPU (WSLg Chrome headful).

## Test tự động (không mạng, không tốn tiền)

```sh
sh tests/remotion/run.sh          # có test mới test_reuse.py (US1, US2) và test_motiongrid.py (US3)
sh tests/filmcheck/run.sh         # có test_shots_incremental.py (US4)
sh tests/run.sh; sh tests/ui/run.sh; sh tests/render/run.sh
```

Kỳ vọng:
- US1: phim giả dựng lần hai → `drawn == []`, md5 từng khung giống. Đổi 1 shot → chỉ shot đó vẽ. Đổi `parts.tsx` hoặc độ dài shot → vẽ toàn phim, có `why_full`.
- US2: fix lần hai không đổi tiếng → `sound == "reused"`, tiếng giống từng byte. Đổi byte `sfx.wav` hoặc `sfxVol` → `rendered`.
- US3: lưới cách mới và cách cũ (giữ trong test làm tham chiếu) cho cùng kích thước, cùng thứ tự khung. Sai khác từng điểm ảnh trung bình < 1/255.
- US4: đổi shot đầu, giữa, cuối → danh sách lỗi của qc tăng dần bằng qc `--full`.

## Đo thật trên whatif-ngu-ho (sau khi gộp 049 và 050; không đo trên whatif-new-school theo quyết định 2026-12-03)

1. `time sh bin/studio remotion render whatif-ngu-ho --no-mix` khi không đổi shot → bước vẽ ≤ 1 phút (SC-001).
2. Sửa 2 shot → `time sh bin/studio remotion fix whatif-ngu-ho S145,S203` → ≤ 3 phút, `sound: reused` (SC-003).
3. `time python tools/remotion/wi/motiongrid.py whatif-ngu-ho` (cả phim) → ≤ 10 phút (SC-004).
4. `time sh bin/studio qc shots whatif-ngu-ho` sau fix 2 shot → ≤ 1,5 phút, rồi `--full` để so danh sách lỗi (SC-005).
