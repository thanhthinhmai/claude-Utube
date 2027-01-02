# What If Remotion

Phần của skill `film-make`; luồng chung ở [SKILL.md](SKILL.md).

## What If Remotion: 8 bước theo template (specs/048)
Khi người dùng nói "làm tập What If: …", "làm video What If về …" (hoặc một câu đề "Nếu…/What if…") mà không chọn bộ máy khác: làm phim Remotion theo đúng 8 bước của template `what-if-animation`. Tri thức ở `tools/remotion/refs/` (`README.md` có bảng đổi đường dẫn template → xưởng). Người dùng chốt ngày 2026-12-02:
- **Tự chạy hết, báo cuối.** Điểm duyệt Script, Shots, Mix: Claude tự duyệt bằng `sh bin/studio point approve <phim> <điểm> --source chat --by claude-auto`, không dừng chờ. Riêng phim có `film.json → "auto_review": false` thì gửi duyệt và chờ như phim thường. Các cổng `qc` và bảng tự soi 11 điểm vẫn chặn cứng, không tự miễn.
- **Chỉ hai chỗ dừng hỏi, đều vì credit ElevenLabs:**
  - Trước bước Voice: in số ký tự và ước tính credit, chỉ thêm `--yes` khi người dùng đồng ý.
  - Trước bước Sound: in kết quả `sfx --dry`, chỉ chạy kèm `STUDIO_RM_PAID=1` khi người dùng đồng ý.
  - Chạy lại phần đã cache (chỉ đổi khoảng nghỉ hay mức tiếng) không tốn credit thì không hỏi.
- **Mặc định 15–25 s**, 45–65 từ. Phim dài hơn: làm từng phần 15–25 s, cùng nhân vật và bối cảnh, mỗi phần qua đủ 8 bước và tự soi, rồi ghép.

Mở phim: `sh bin/studio remotion new <phim> --whatif` (ghi `film.json → "method": "whatif"`), `job start` như mọi phim. Ngôn ngữ theo kênh hoặc theo yêu cầu (tiếng Việt được).

Template (specs/052): người dùng nói "theo template <tên>" hoặc "giống phim <phim>" thì mở bằng `sh bin/studio remotion new <phim> --template <tên>` thay cho `--whatif` (xem `sh bin/studio remotion template list`; mô tả và ảnh ở `my-styles/<tên>/STYLE.md`). Phim mới có sẵn phần vẽ riêng (`parts.tsx`), look (`index.tsx`), giọng, khoảng lặng, nhạc theo tâm trạng và khung chương; vẫn đi đủ 8 bước với đề mới, dùng lại phần vẽ riêng ở bước Storyboard và đổi look (chip, màu năng lực) theo đề. Phim xong mà người dùng muốn giữ khuôn: `sh bin/studio remotion template save <phim> <tên>` (thêm `--force` để cập nhật template cùng tên).

1. **Script.** Đọc `refs/formula.md`.
   - Tìm trên YouTube xem đề đã có tập trùng chưa. Trùng thì đổi năng lực hoặc luật, không làm lại tựa của kênh khác.
   - Chốt từ khoá của năng lực, luật, 3 màn demo tăng dần, và cú ngoặt: một sự thật có con số, tính và ghi nguồn trong `science`.
   - Viết `episode/episode.json`: `title` hai dòng, `script` mỗi nhịp một mục, `science`. 45–65 từ, câu nào cũng phải là một hình nhìn thấy được.
   - Nối vào luồng chung: `script check`, rồi tự duyệt điểm Script.
2. **Voice.** Dừng hỏi credit (xem trên), rồi `sh bin/studio remotion wi <phim> voice --yes`. Kiểm độ dài 15–25 s và mốc từ. Muốn chỉnh khoảng nghỉ thì sửa `gaps` trong `episode.json` rồi chạy lại: miễn phí, không hỏi.
3. **Shot list.** Đọc phần Pace và Shot vocabulary của `refs/look.md`.
   - Thêm `shots`, `edit`, `fx` vào `episode.json`, thường 9–14 shot, mỗi lần cắt đổi cỡ và góc.
   - `remotion wi <phim> plan` ra `timeline.json` và `out/shotlist.md`.
   - Phải đạt: đoạn mở ≥ 27 cắt mỗi phút, không shot tĩnh quá khoảng 3 s, không hai shot liền nhau trùng cả cỡ lẫn góc.
   - `qc plan <phim>`. Sửa mọi điều bị báo trước khi vẽ.
4. **Storyboard.** Đọc `refs/kit.md`.
   - Viết `episode/shots.tsx`: mỗi shot một component, là hàm thuần theo `t`, chép mẫu từ các tập mẫu. Viết `index.tsx`. Ở bước này mỗi shot chỉ cần đúng ở khung `key`.
   - Bối cảnh thiếu thì dựng bằng room kit trong `episode/parts.tsx`, không sửa kit.
   - `remotion build <phim>`, rồi `remotion wi <phim> stills` và `remotion wi <phim> board` ra `out/storyboard.jpg`.
5. **Self-check: không được bỏ.**
   - `remotion selfcheck <phim> --init`.
   - Xem `storyboard.jpg`, rồi mở từng ảnh ở cỡ thật. Chấm thật thà từng shot theo 11 điểm của `refs/look.md`: `read, sizes, light, pop, depth, full, perspective, acting, continuity, text, ours`.
   - Ghi điểm trượt: `selfcheck <phim> --set S3 "light=fail không có nguồn sáng"`. Shot đạt cả 11 điểm: `--pass S1,S2`.
   - Tra `refs/traps.md` trước khi tự nghĩ cách sửa. Sửa, dựng lại ảnh của đúng các shot đó (`wi stills S3`), chạy `--init` (shot đổi mã thì về "chưa soi"), soi lại.
   - Lặp tới khi `selfcheck` báo ✓. Chạy thêm `qc shots <phim>`, rồi tự duyệt điểm Shots.
   - `remotion render`, `fix` và `wi master` từ chối phim What If khi bảng tự soi chưa đạt hoặc đã cũ so với mã shot.
6. **Animate.**
   - Cho từng shot chuyển động từ tư thế khoá: `poseAt` có lấy đà, giữ nhịp, quán tính; `faceAt` cho biểu cảm; máy quay bằng `kf`; `fx`. Không dùng `Math.random`, không giữ state.
   - Bản nháp: `remotion render <phim> --no-mix` (GPU, qua stage; `wi master` không tự dựng hình, chỉ chuẩn âm lượng bản đã dựng), rồi `remotion wi <phim> motiongrid S2 S5`.
   - Đọc lưới như sách lật, theo bảng kiểm chuyển động của `refs/look.md`: lấy đà, giữ 2 khung, quán tính, không gì đứng yên quá khoảng 1 s, hành động rơi đúng từ trong khoảng 3 khung.
   - Sửa và dựng lại tới khi đọc được. Shot đổi mã thì phải soi lại ở bước 5.
6b. **Board: ảnh lật trước video (specs/073).** Phim Remotion mới có `film.json → "board": true` (phim cũ bật bằng `points <phim> on board`). Không tự duyệt điểm này, kể cả phim What If tự chạy: chủ xưởng duyệt.
   - `sh bin/studio board build <phim> [--chapter C01 | S3,S7]`: mỗi shot một dải 5 khung từ đầu tới cuối shot, vẽ trên GPU (mã 3 = rơi về software: dừng, hỏi). Không nêu shot thì chỉ vẽ shot đã đổi; dòng `reaches …` liệt kê mọi shot (mọi chương) mà một phần dùng chung đã đổi với tới: vẽ và soi lại hết các shot đó.
   - Mở từng `board/S#.jpg` như người xem, ghi 15 mục: 11 điểm What If và 4 điểm vật lý chặn: `contact` (ngồi, đứng, tựa phải chạm mặt đỡ: ghế, giường, sàn), `cause` (đồ vật chỉ chuyển động khi có tay hay lực tác động, đồng xu phải có tay tung), `task` (việc làm đúng cách làm thật: rửa trong chậu, cọ, viết, tung), `place` (đồ đạc đúng chỗ: chậu trong mặt tủ bếp, bát đĩa trong chậu). `board check <phim> S3 --item contact --fail "ngồi lơ lửng trên giường" --at 52,60` hoặc `--pass`. Điểm What If ghi ở đây cũng vào `selfcheck.json`.
   - Sửa, `board build` lại đúng các shot đó, soi lại tới khi `board status` sạch, rồi `board send <phim>` và `review request --kind board` (hoặc gửi ảnh trong chat khi không có app).
   - Ghi chú ("Send notes to Claude"): `board note list <phim>` → sửa shot có ghi chú → `board build <phim> <shot>` → `board check` → `board note reply <phim> <mã> --text "…" [--done]` → gửi lại. Không dựng video trong vòng này.
   - `remotion render` và `fix` từ chối khi Board chưa được duyệt hoặc ảnh lật đã cũ so với mã shot.
   - **Board theo phần (specs/075)**, cho phim dài làm từng đoạn:
     - Khai báo `episode.json → board.parts`: `"chapters"`, hoặc `{"P1": "S1-S60", "P2": {"shots": "S61-S120", "title": "…"}}`. Mỗi shot phải thuộc đúng một phần.
     - `board parts <phim>` in trạng thái từng phần. Gửi từng phần bằng `board status|send <phim> --part P1`.
     - Chủ xưởng duyệt từng phần trên app (nút "Approve P1") hoặc trong chat (`point approve <phim> board --part P1 --source chat`, chỉ khi chủ xưởng đã duyệt).
     - `remotion fix` chỉ chờ các phần chứa shot được dựng; `remotion render` cả phim chờ mọi phần.
     - Sửa ghi chú: chỉ đụng shot có ghi chú, để phần đã duyệt giữ nguyên "approved".
   - **"Sửa theo ghi chú Board <phim>"** (chữ copy từ nút "Copy notes" của Board trên app, có thể kèm ảnh copy bằng "Copy picture"):
     1. Chạy `board note list <phim>` và mở các ảnh `board/S#.jpg` được nêu, cùng mọi ảnh kèm (`picture: board/note-images/…`, ảnh chủ xưởng dán vào ghi chú). Ghim đánh số theo thứ tự ghi chú, toạ độ tính bằng % của ảnh.
     2. Liệt kê lại từng ghi chú cho chủ xưởng trước khi sửa.
     3. Sửa shot, `board build`, soi lại.
     4. Trả lời từng ghi chú bằng `board note reply … --done`, rồi gửi duyệt lại.
7. **Sound.** Đọc `refs/sound.md`.
   - Thêm `sound` vào `episode.json`: mỗi hành động nhìn thấy được một tiếng, có ambience, nhạc nền.
   - `remotion wi <phim> sfx --dry`, dừng hỏi credit, rồi `STUDIO_RM_PAID=1 sh bin/studio remotion wi <phim> sfx`.
   - `remotion wi <phim> mixcheck` tới khi chỉ còn chỗ chồng tiếng cố ý. Mọi từ phải to hơn tiếng và nhạc ít nhất 3 dB. Tiếng minh hoạ một từ đặt ở khoảng lặng ngay sau từ đó, lùi 4–6 khung.
   - Tự duyệt điểm Mix.
8. **Master và giao.**
   - `remotion render <phim>`: dựng trên GPU, tự `mixcheck` và `master`, ra −14 LUFS, đỉnh dưới −1 dBTP, kèm `report.json`.
   - Xem hết video một lượt, có tiếng. `qc <phim>`. Gói đăng như phim Remotion (specs/046).
   - Phim mới lên app bằng `job done … --film`. Bản đã có trên app chỉ đổi qua `film replace` khi người dùng duyệt.
   - Tin giao ghi: độ dài, LUFS, số cắt mỗi phút ở đoạn mở, **số credit ElevenLabs** (đọc lại bộ đếm trước khi báo), các điểm đã tự duyệt, những gì còn muốn sửa. Gửi kèm `storyboard.jpg`.

## Tập What If dài (specs/049)
Khi tập What If dài hơn 60 s (tập đầy đủ 7–10 phút của `refs/formula.md`, kết "Part 1"): **một phim, nhiều chương**, vẫn 8 bước ở trên, với các chỗ khác sau:
- **Kịch bản theo chương.** `episode.json` có `chapters` (`[{"id": "C01", "beat": 1, "title", "mood"}]`, id `C` + 2 số, nhịp 1–7 không giảm) và mỗi khối `script[]` có `chapter` (các khối của một chương liền nhau). Chia chương theo 7 nhịp của `refs/formula.md`, 10–20 chương, mỗi chương 400–900 ký tự. Chương nhịp 4 mang số liệu thật, có nguồn. `mood` để trống thì nhịp 1–3 là `fun`, 4–6 là `dark`, 7 là `climax`.
- **Giọng (hỏi credit lần 1).** `remotion wi <phim> voice` in số ký tự từng chương và tổng rồi dừng (mã 1). Báo người dùng, đồng ý thì thêm `--yes`. Mỗi chương đọc riêng, cache riêng: sửa một chương chỉ đọc lại chương đó (`--only C03` để đọc riêng). Lệnh tự sửa mốc đầu câu của eleven_v3, siết khoảng nghỉ, ghép thành `public/voice.wav`, `episode/words.json`, `episode/chapters.json`. API lỗi giữa chừng (mã 3): các chương đã đọc được giữ, chạy lại để đọc nốt.
- **Mốc từ là số đo, không gõ tay.** Không sửa `words.json`, `voices/words.json`, `align.json` bằng tay để qua một luật; luật của plan không khớp giọng thì sửa ở hình (shot, điểm cắt, `tail`). **Giọng đã duyệt là của chủ xưởng:** không đổi tệp giọng, mốc từ hay câu đọc (cắt khoảng lặng, ghép lại, đọc lại, kể cả khi không tốn credit) khi chưa hỏi; hỏi trước kèm lý do và cách khác, đồng ý rồi mới sửa và gửi duyệt Voice lại (2026-12-23: phim mưa bay lên đổi giọng đã duyệt để qua luật `tail`).
- **Nhịp.** 90 s đầu nhanh như tập ngắn (≥ 27 cắt/phút, shot ≤ 3,2 s). Phần sau ≥ 13 cắt/phút, shot tới 12 s nhưng luôn có hành động bên trong (`refs/look.md`). `qc plan` tự dùng luật này cho phim What If > 60 s.
- **Storyboard và tự soi theo chương.** `wi <phim> stills --chapter C03`, `wi <phim> board [--chapter C03]` → `out/board-C03.jpg`. `selfcheck <phim> --chapter C03` và `--pass C03`; `selfcheck` in thêm dòng tóm mỗi chương. Làm và soi lần lượt từng chương. `render` báo chương nào còn chưa đạt.
- **Nhạc theo tâm trạng (hỏi credit lần 2, cùng lúc với tiếng).** `episode.json` → `sound.moods` (`{"fun": ["prompt", 90], "dark": [...], "climax": [...]}`, 3–4 đoạn 60–120 s). `wi <phim> music --dry` liệt kê, rồi hỏi credit cho nhạc và tiếng cùng một lần. Sau đó `STUDIO_RM_PAID=1 … wi <phim> music` (Music API bị từ chối, mã 3: thêm `--fallback`). Lệnh dựng một bed dài bằng cả tập, đổi theo chương, có crossfade, rồi ghi `sound.music.clip`. `wi sfx` của tập dài tự chạy `music` trước. Các đoạn nhạc nằm trong thư viện, dùng lại được cho tập sau.
- **Dựng.** `remotion render` cả tập trên GPU. Sửa vài shot bằng `remotion fix <phim> S40,S41`. Sau bản nháp chạy `remotion holds <phim>` để tìm shot đứng yên 3 s, thêm hành động vào các shot đó.
- **Giao.** Master in và ghi `out/report-long.json`: độ dài, cắt/phút đoạn mở và phần sau, số chương, số shot, ký tự giọng, giây nhạc. Credit đã tiêu nằm ở `out/costs-long.json`.
- **Nhiều phiên.** Tập dài làm qua nhiều phiên. Cuối mỗi phiên (hoặc khi người dùng nói "đóng gói"), ghi `films/<phim>/HANDOFF.md` gồm: chương đã xong tới bước nào, chương đang dở, lệnh kế tiếp.
