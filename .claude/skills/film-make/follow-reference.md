# Theo một video mẫu

Phần của skill `film-make`; luồng chung ở [SKILL.md](SKILL.md).

## Theo một video mẫu (specs/067)
Khi người dùng muốn phim Remotion "dựng theo video mẫu" (máy quay, nhịp, diễn xuất, tiếng theo một video đã học): **chỉ học tay nghề**. Câu chuyện, lời đọc, nhân vật, bối cảnh phải là của mình; không chép lời hay hình của kênh mẫu (phim thử nội bộ như `ifn-follow` là ngoại lệ đã biết, không đăng).
1. **Học.** `learn <bộ mẫu>` như thường (shots, camera, `words.json`, `sfx.json`), rồi `sh bin/studio learn captions <bộ mẫu>` (phụ đề YouTube: người đăng làm trước, tự động sau; căn vào `words.json`; giữ đánh dấu `[music] [crying]…`) và `learn lines <bộ mẫu>` (câu và đánh dấu theo từng shot mẫu, `profile/<v>/lines.json`). Video không có phụ đề: `lines` dùng `words.json`.
2. **Viết.** Mỗi shot của phim chọn một shot mẫu cùng việc (đọc `lines.json` để biết shot mẫu nói gì); ghi `episode.json` → `follow: {"set": "<bộ mẫu>", "shots": {"S1": {"ref": "v01:S028"}, …}}`. Shot mẫu đo không tin được (máy trôi theo nước, khói…) thì thêm ghi đè `PICTURE`-style vào shot đó **kèm `why`** (thiếu lý do thì lệnh từ chối).
3. **Dựng máy.** `sh bin/studio remotion follow <phim>` (in bảng: move, zoom, ease, drift) → `--write` ghi `episode/follow.tsx` (`FOLLOW`, `FollowMove` của `'../../engine/follow'`: zoom log z0→z1 trên ease đo được, drift đảo dấu, kéo bắt đầu 1/(1−p)). Không sửa tay `follow.tsx`.
4. **So.** Sau bản nháp: `remotion compare <phim>` (zoom ≤ 1 điểm, ease ≤ 0,10 mỗi phần tư, chiều drift; ra `out/compare.json`), `remotion strip <phim> --shots S4` (ảnh phim trên, mẫu dưới), `remotion sbs <phim>` (video mẫu|mình). Sửa shot lệch rồi so lại.
5. **Giọng.** Như thường; `wi plan` tự ghi `episode/shot-words.json` (mỗi shot: từ và khung). Xem bảng bằng `remotion words <phim>`.
6. **Neo diễn xuất vào lời.** Hành động chính của shot rơi 0–4 khung sau từ của nó. Khai báo `episode.json` → `keys: {"S4": [{"word": "hand", "frame": 9, "what": "…"}]}` (`n` khi từ lặp). `qc plan` báo `rm_key_word` (lệch, gợi ý khung từ + 2) và `rm_key_word_missing` (từ không có trong shot). Miễn chỉ người dùng.
7. **Tiếng.** `remotion sound-suggest <phim>`: theo bối cảnh của shot mẫu, loại tiếng và mật độ mỗi phút của mẫu, đánh dấu phụ đề, tiếng nào thư viện đã có. Dùng làm gợi ý cho `sound.events`; tiếng mới vẫn qua `wi sfx --dry` và hỏi credit.
8. **Ra phim và lên app.** `remotion render` như thường. Lên app (kể cả app chạy trong distro WSL `ClaudeUtube`): **luôn** `sh bin/studio film pull <phim>` trước, rồi `film push <phim>`. Push từ chối khi app có sửa chưa kéo về (Fix with Claude, ghi chú mới) và in lệnh pull; giữ bản trước của video; so md5 sau khi chép. Không bao giờ chép tay (`tar`, `cp`) vào kho của app: ngày 2026-12-14 cách đó đã xoá 5 bản sửa của app.
