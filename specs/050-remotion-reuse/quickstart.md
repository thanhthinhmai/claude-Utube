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

## Kết quả đo (2026-12-03)

| Tiêu chí | Kết quả | Cách đo |
|---|---|---|
| SC-001 master không đổi: không vẽ | **Đạt (thật)**: whatif-ngu-ho `remotion render` lần hai: `0 shots to draw`, `sound: reused`, cả lượt kể cả mixcheck và master **108 s** (trước ~45 phút). Phim giả: md5 từng khung giống | `remotion render` trên GPU (RTX 5060), `test_second_render_draws_nothing` |
| SC-002 có k shot đổi: chỉ vẽ k shot | **Đạt (phim giả)**: đổi S2 thì vẽ 30/90 khung, các shot khác giống từng khung | `test_changed_shot_only` |
| SC-003 fix khi tiếng không đổi | **Đạt (thật)**: `remotion fix whatif-ngu-ho S20,S25`: vẽ 16 s, ghép xong **53 s**, `sound: reused`; cả lượt kể cả master 161 s (trước ~9,5 phút + master) | `remotion fix` trên GPU, `SoundCacheTest`, `CliFixTest` |
| SC-004 lưới chuyển động cả phim | **Đạt (thật)**: whatif-ngu-ho, 240 shot, 8 338 khung đọc hết trong **33 s**, chỉ đọc. Ước tính cũ ~2 giờ | `motiongrid.stream` trên `whatif-ngu-ho-raw.mp4` |
| SC-005 qc shots tăng dần bằng qc đầy đủ | **Đạt (thật)**: sửa S20 → `fix` → `qc shots`: đo lại S19–S21, gán nhãn lại 3, dùng lại 237, **21 s** (đầy đủ: 58 s cắt từ video, 273–357 s khi vẽ bằng Remotion). Phim giả: lỗi giống `--full` | `qc shots` trên whatif-ngu-ho, `test_qc_incremental` |
| SC-006 ước tổng cho một phim như whatif-ngu-ho | **Ước ~2,9 giờ** (5,2 giờ trước; ~3,9 giờ nếu chỉ gom lỗi). Không làm lại phim | xem dưới |

Giới hạn thấy khi đo thật: chạy `qc shots` lúc đã sửa code shot mà chưa `fix` thì video thô không còn khớp, qc vẽ cả phim bằng Remotion và thay số đo gốc; lượt qc sau `fix` khi đó cũng đo cả phim. Đi đúng luồng sửa → `fix` → `qc shots` thì không gặp.

Cách ước SC-006, dựa trên số đo của whatif-ngu-ho, theo quy trình gom lỗi với một lượt fix:
- Bỏ ~29 phút master vẽ lại toàn phim: master giờ chỉ chạy bước trộn.
- Fix: ~10,5 phút còn ~2 phút, vì không dựng lại tiếng 8,6 phút.
- qc shots sau fix: 5–7 phút còn ~1 phút, vì chỉ đo shot đổi và chỉ gán nhãn lại các shot đó.
- Kiểm chuyển động cho cả phim: 33 s, trước đây phải bỏ vì mất ~2 giờ.

Người dùng quyết định (2026-12-03): không đo thật trên whatif-new-school.
