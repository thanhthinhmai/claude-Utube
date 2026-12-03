# Research: 050 Phim Remotion không dựng lại thứ không đổi

Số đo lấy từ `whatif-ngu-ho` (240 shot, 16 557 khung, 2026-12-02).

## R1. Khi nào video thô dùng lại được (US1)

- **Decision**: Thêm hàm `film.reuse_key(doc)` trả về "khoá hình chung" và mã từng shot. Lệnh `render` dùng lại video thô khi:
  - khoá hình chung trùng với khoá trong `build.json`;
  - tỉ lệ dựng giống;
  - `renderer` của lần trước là `gpu`;
  - `splice.frame_count(raw)` bằng `total`.

  Khi đủ các điều kiện trên:
  - shot có mã khác → gọi `fix()` cho các shot đó;
  - không shot nào khác → bỏ bước vẽ.

  Khoá hình chung là SHA-256 của:
  - `kit_hash` (mọi tệp bộ dựng chung);
  - `index.tsx`, `parts.tsx`;
  - phần đầu `shots.tsx` trước `export const S…` đầu tiên;
  - `timeline.json` bỏ khoá `audio`;
  - `episode.json` bỏ khoá `sound`.
- **Rationale**: Mã từng shot (`F.shot_hashes`) đã có và đã được `fix` dùng (specs/044 FR-011). Code giữa hai `export` thuộc shot đứng trước nên đã nằm trong mã shot đó. Vì vậy chỉ còn phần đầu tệp và các tệp khác là phần chung. `timeline.json` gồm `segments`: độ dài shot đổi thì khoá đổi, nên vẽ lại toàn phim (splice cần cùng số khung). `audio` và `sound` chỉ ảnh hưởng tiếng: `sound` là danh sách tiếng động mà `wi sfx` dùng để làm `sfx.wav`, kit không đọc.
- **Alternatives considered**:
  - Giữ thư mục `.parts` theo từng phần, khoá theo mã các shot trong phần. Cách này vẽ lại cả phần ~340 khung khi một shot đổi, phải giữ ~1 GB phần trên đĩa, và vẫn phải nối lại. Splice theo shot đã có sẵn và chính xác hơn.
  - Chỉ dựa vào `film_hash` hiện có. Mọi sửa shot đều đổi `film_hash`, nên không phân biệt được.
  - Biết shot nào dùng tệp kit nào để vẽ lại ít hơn khi kit đổi. Cách này phức tạp và kit ít khi đổi giữa nháp và master (YAGNI).

## R2. Khoá tiếng (US2)

- **Decision**: Dùng `film.audio_key(doc)`, là SHA-256 của:
  - `timeline.json["audio"]`, `fps`, `total`;
  - nội dung byte của từng tệp mà `audio.voice|sfx|music` trỏ tới (trong `public/`);
  - `kit/episode.tsx`;
  - `package-lock.json` của `tools/remotion` (bản Remotion).

  Tiếng đã dựng nằm ở `out/.cache/sound-<key>.aac`, chỉ giữ một tệp. `sound()` dùng tệp này khi:
  - khoá trùng;
  - độ dài tệp (ffprobe) lệch ≤ 1 khung so với `total/fps`.

  Nếu không thì dựng lại rồi lưu vào đó.

  Không cache, luôn dựng lại, khi `index.tsx`, `parts.tsx` hoặc `shots.tsx` có chữ `<Audio` hoặc `Audio` nhập từ `remotion`: tiếng có thể nằm trong shot. Không cache cả khi một tệp tiếng không đọc được.
- **Rationale**: Theo `kit/episode.tsx` dòng 136–138, tiếng của phim Remotion chỉ là ba `<Audio>` (lời đọc, tiếng động, nhạc) với âm lượng, đặt suốt phim. Đầu vào vì thế đóng và đếm được. Chỉ băm byte tệp, không đưa âm thanh vào mô hình nào (an toàn với Sonniss).
- **Alternatives considered**:
  - Tự trộn tiếng bằng ffmpeg thay Remotion. Cách này nhanh hơn nữa nhưng đổi cách trộn, có thể lệch mức so với bản đã duyệt. Không làm.
  - Khoá theo mtime. Không chắc khi tệp được chép lại.

## R3. Lưới chuyển động một lượt (US3)

- **Decision**: Một lệnh ffmpeg cho mỗi lần chạy:
  - `-vf select='eq(n\,f1)+eq(n\,f2)+…',scale=480:270`;
  - `-vsync 0` (hoặc `-fps_mode passthrough`);
  - xuất `image2pipe` dạng `rawvideo rgb24` ra stdout.

  Python đọc từng khối 480×270×3 byte theo thứ tự khung. Danh sách khung lớn (> ~2 000 phần tử trong biểu thức) được chia thành các đoạn liền nhau. Mỗi đoạn dùng `-ss` (tìm nhanh tới gần đầu đoạn) cộng `select` theo `n` tương đối. Nhãn, bố cục và chất lượng JPEG giữ nguyên.
- **Rationale**: Cách cũ chạy một ffmpeg cho mỗi khung, giải mã từ đầu video. Với N khung, chi phí là O(N²): ~7 000 khung × trung bình 4,5 phút video. Giải mã một lượt 9 phút 1080p mất ~1–3 phút trên máy này.
- **Alternatives considered**:
  - `-ss` riêng cho từng khung. Tìm nhanh rơi về keyframe gần nhất, có 240 keyframe, nên vẫn giải mã ~1–2 s mỗi khung. 7 000 khung thành ~2–3 giờ, không đạt.
  - PyAV hoặc OpenCV. Thêm phụ thuộc mới, không cần.

## R4. qc shots tăng dần (US4)

- **Decision**:
  1. Sau mỗi lần qc shots của phim Remotion, lưu `.check/shots/frames.json`, gồm:
     - `base`: khoá chung, giống R1 cộng `voice.wav`, `words.json`, `style`, mode;
     - `shot_hashes`;
     - bản ghi đầy đủ của từng khung (`m`, `texts`, `focus`, `file`…);
     - ảnh JPEG giữ nguyên trong `.check/shots/`.
  2. Lần sau, khi `base` trùng và không có `--full`:
     - tập đo lại = shot có mã khác ∪ shot liền trước và liền sau;
     - chỉ vẽ (hoặc cắt từ video) và đo các khung của tập đó, rồi ghép với bản ghi cũ;
     - chạy `score`, `shot_grammar`, `motion_rules` trên toàn bộ.
  3. Nhãn cỡ và góc máy (`labels.json`, do `claude -p` gán) cũng tăng dần: chỉ gán nhãn cho tập đo lại khi `labeler.version()` giống. Nhãn được ghi kèm mã shot.
  4. Kết quả ghi `tiers.save_tier` với `fingerprint` của phim hiện tại, và `measures.incremental = {redrawn: [...], reused: n}`.
- **Rationale**: Các luật trên toàn phim (nhịp, phân bố cỡ, ngữ pháp cắt) chạy lại trên số đo gộp, nên kết quả bằng một lần qc đầy đủ khi khung của shot không đổi giống hệt nhau.
  - Ở chế độ `video`, khung cắt từ video thô sau fix vẫn giống từng byte ở các shot không đổi, nhờ splice copy theo keyframe.
  - Ở chế độ `still`, Remotion vẽ cùng code thì cho cùng ảnh.

  Việc gọi `claude -p` để gán nhãn lại cho cả 240 shot sau mỗi fix là một phần lớn của 5–7 phút.
- **Alternatives considered**:
  - Duyệt Shots theo từng shot. Để ngoài phạm vi (spec FR-012).
  - Chỉ đo shot đổi, không đo shot kề bên. Luật cắt (nhảy hình, 180°) so cặp kề nhau, nên phải đo lại cả cặp.
- **Kiểm chứng bắt buộc**: Test so tăng dần với đầy đủ trên phim giả (rmfake) ở 3 vị trí đổi. Thêm một lần đo thật trên `whatif-ngu-ho` (SC-005).

## R5. Chỗ đặt và an toàn khi ngắt

- **Decision**:
  - `render()` dùng lại thì không đụng `.parts` và không xoá video thô cho tới khi kết quả mới đã kiểm số khung (giống `fix`).
  - Hồ sơ dựng (`build.json`) thêm các khoá sau, chỉ ghi sau khi thành công: `reuse_key`, `audio_key`, `reused`, `drawn`, `why_full`.
  - Phim cũ không có `reuse_key` → vẽ toàn phim, `why_full = "no record"`.
- **Rationale**: Theo spec, một lần chạy bị ngắt không được để lại trạng thái sai.
