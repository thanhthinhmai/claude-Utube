# Research: 049

## R1. Giọng theo chương: tập con trên sân khấu
- **Decision**: mỗi chương là một tập con. `stage.py` liên kết:
  - `.rm/src/episodes/<slug>--<cid>` → `films/<phim>/chapters/<cid>/episode` (episode.json chỉ có lời của chương, cùng `voice`, `gaps`);
  - `public/<slug>--<cid>` và `out/<slug>--<cid>` vào cùng thư mục chương.

  `wi/voice.py <slug>--<cid>` chạy nguyên. Cache của nó (`voice_meta.json` theo dấu lời + giọng) nằm trong thư mục chương nên xoá `.rm` không mất.
- **Rationale**: không sửa `wi/`. Sửa một chương chỉ đổi dấu của chương đó, đúng FR-004. Ước tính ký tự tính lại bằng đúng công thức dấu của `voice.py` (sha1 của `[text, V]`) để biết chương nào sẽ gọi API.
- **Alternatives**:
  - Gọi API trực tiếp từ `longep`: bỏ, vì trùng code của `voice.py`.
  - Một lượt cả tập: bỏ, vì vượt giới hạn ký tự và sửa một câu phải đọc lại tất cả.

## R2. Giới hạn ký tự một lượt
- **Decision**: chương quá 4.500 ký tự (giới hạn eleven_v3 là 5.000 một lượt, theo trang models của ElevenLabs) được tách tại ranh giới câu thành tập con `<cid>a`, `<cid>b`. Thường không xảy ra (chương khoảng 400–900 ký tự).
- **Rationale**: chừa chỗ cho thẻ cảm xúc; ranh giới câu giữ ngữ điệu.

## R3. Sửa mốc đầu câu (bẫy eleven_v3)
- **Decision**:
  - Sau khi `voice.py` đọc chương, `longep` dời mốc bắt đầu của từ đầu câu tới chỗ năng lượng tiếng vượt ngưỡng (khung 10 ms, ngưỡng −35 dBFS so với đỉnh) trong `words_raw.json`.
  - Bản gốc lưu ở `words_raw.orig.json`, kèm dấu `onset_sig` trong `chapters/<cid>/out/onset.json` để không sửa hai lần.
  - Sau đó chạy lại `voice.py` (cache, miễn phí) để siết khoảng nghỉ.
- **Rationale**: phim thử 048 dài 35,5 s trước khi sửa và 25,6 s sau khi sửa. Cách sửa tay hôm đó được đưa vào code.

## R4. Ghép chương
- **Decision**:
  - `voice.wav` các chương nối với khoảng nghỉ `gaps.chapter` (mặc định 0,45 s) và fade 4 ms ở hai đầu. Mốc từ cộng độ lệch.
  - Ghi `episode/words.json`, `public/voice.wav` của tập chính, và `episode/chapters.json` (`[{id, beat, title, mood, s, e}]`, giây).
  - `wi/plan.py` chạy nguyên trên tập chính; cue tìm từ sau lần cắt trước nên không vướng với 10 phút lời.
- **Rationale**: plan, sfx, board đọc `words.json` của tập chính như tập ngắn.

## R5. Luật nhịp phim dài
- **Decision**:
  - `WHATIF_LONG = {open_s: 90, open_cpm: 27, open_shot_max: 3.2, rest_cpm: 13, shot_min: 0.7, shot_max: 12, silence_max: 0.40, cut_after: 0, key_shot: 0}`.
  - Giới hạn shot dài tính theo thời điểm bắt đầu shot (trong 90 s đầu thì 3,2 s, sau đó 12 s).
  - Cắt/phút đo riêng hai đoạn. Đoạn ngắn hơn 30 s thì không xét cắt/phút.
  - Áp khi phim là What If và độ dài > 60 s.
- **Rationale**: `look.md`: thể loại khoảng 27 cắt/phút trong 90 s đầu, đoạn mở nhanh gấp đôi phần sau, shot giữ tới khoảng 12 s.

## R6. Nhạc theo tâm trạng
- **Decision**:
  - `sound.moods: {"fun": ["prompt", 90], …}`, sinh bằng ElevenLabs Music (`/v1/music`, `music_length_ms` 3 s–10 phút, chỉ tài khoản trả phí). Lưu vào thư viện như clip (`library/sfx/<mood>-<hash>.mp3`).
  - `longep` dựng một "bed" dài bằng cả tập: mỗi chương phát đoạn của tâm trạng nó, tiếp từ chỗ tâm trạng đó dừng lần trước (vòng lại khi hết), crossfade 1,5 s khi đổi tâm trạng. Bed ghi thành clip thư viện `bed_<slug>-<hash>` theo dấu của kế hoạch nhạc, và `episode.json → sound.music.clip` trỏ tới nó.
  - `wi/sfx.py` thấy clip đã có nên không gọi API, rồi tự trộn và đặt mức như nhạc thường.
  - Không có API nhạc (lỗi 401/403/404): báo, và đề xuất `sound-generation` 30 s × 3 mỗi tâm trạng (hỏi credit lại).
- **Rationale**: không sửa `sfx.py`; mức nhạc, `reverse_looks`, `mixcheck` giữ nguyên. Đoạn 60–120 s với chương 30–60 s thì không lặp nguyên văn quá 2 lần liền (FR-010, có test).
- **Chưa rõ**: giá credit của Music API (trang chính thức không ghi). `--dry` in số giây cần sinh; số credit thật đọc từ bộ đếm sau khi sinh.

## R7. Soi shot giữ lâu (`holds`)
- **Decision**:
  - Đọc `out/<slug>-raw.mp4`. Với mỗi đoạn > 3,2 s, lấy khung 4 lần mỗi giây ở 160×90 xám (ffmpeg) và đo trung bình chênh lệch giữa hai khung liên tiếp.
  - Một cửa sổ 3 s mà mọi chênh lệch < 0,6 (thang 0–255) là "đứng yên": báo mã shot, giây, cách sửa.
  - Mã 1 nếu có shot đứng yên.
- **Rationale**: FR-007; nhẹ hơn mô hình, đo được.

## R8. Storyboard, tự soi theo chương
- **Decision**:
  - Shot thuộc chương có khoảng giây chứa điểm bắt đầu đoạn đầu tiên của shot.
  - `wi stills --chapter C03` truyền danh sách shot cho `_stills`.
  - `wi board --chapter C03` dựng bảng bằng Pillow trong `longep` (cùng bố cục với `board.py`: ảnh, mã, cỡ, giây, lời), ghi `out/board-C03.jpg`. Không gọi `board.py` vì nó không lọc được.
  - `selfcheck` in thêm một dòng mỗi chương (`C03 pass 12/12` / `C04 fail 2, stale 1`). `--chapter` lọc. `--pass` nhận `C03` (mọi shot của chương).
- **Rationale**: chặn render vẫn là chốt theo shot của 048; chương chỉ là cách xem và cách đánh dấu.

## R9. Báo cáo
- **Decision**: `master()` của tập dài in và ghi vào `out/report-long.json`: độ dài, cắt/phút 90 s đầu và phần sau, số chương, số shot, ký tự giọng đã trả (cộng từ `chapters/*/out/voice_meta.json` của lượt có gọi API, ghi ở `out/costs-long.json`), giây nhạc đã sinh.
- **Rationale**: khoá ElevenLabs hiện không đọc được lịch sử (401), nên tính theo ký tự và giây.
