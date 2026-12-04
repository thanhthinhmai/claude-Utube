# Làm việc với agent

Cách giao việc cho Claude Code trong dự án, khi nào Claude dừng hỏi bạn, cách khép một phiên dài, và cách cho agent bên ngoài dùng xưởng qua API.

## Claude Code trong dự án

Mở thư mục `claude-Utube` trong VS Code (tiện ích Claude Code) hoặc chạy `claude` trong terminal tại thư mục đó. Claude tự đọc `CLAUDE.md` và biết các luật của xưởng.

Mỗi yêu cầu đi đúng **một** luồng:

| Bạn nói | Claude làm theo |
|---|---|
| "làm phim…", "làm video…", "làm tập What If về…", "sửa theo ghi chú phim…" | Skill **film-make** (luồng làm phim) |
| "học phong cách của kênh…", "clone style video này" | Skill **style-learn** (luồng học phong cách) |
| "thêm tính năng…", "sửa lỗi của xưởng…" | Quy trình **spec-kit** (xây xưởng) |

Không cần gõ lệnh: nói mục tiêu, đề tài, độ dài, ngôn ngữ, phong cách hay template muốn dùng. Ví dụ:

- "Làm tập What If dài tiếng Anh, theo template bunker-days, đề: nếu phải sống dưới lòng đất 1000 ngày."
- "Học phong cách kênh https://www.youtube.com/@ten-kenh, 12 video gần nhất, tên bộ là ten-kenh."
- "Sửa theo ghi chú phim thousand-days."

## Khi nào Claude dừng hỏi

Claude tự chạy các bước nối tiếp nhau, chỉ dừng khi cần quyết định của bạn:

- **Tốn tiền**: trước khi đọc giọng hay tạo nhạc, tiếng bằng ElevenLabs, Claude in số ký tự hoặc giây và hỏi. Chạy lại phần đã có sẵn thì không hỏi.
- **Chọn giữa các phương án**: kiểu máy quay, giọng đọc, có miễn một luật kiểm hay không. Chỉ bạn được miễn các cổng kiểm (ví dụ cổng chuyển động).
- **Duyệt**: với phim đang thử, Claude tự duyệt các điểm trung gian và báo ở cuối. Phim thật thì gửi duyệt lên app và chờ.
- **Giao phim**: thay bản phim đã có trên app (`film replace`) và gộp code vào `main` luôn chờ bạn đồng ý.

Muốn đổi cách làm thì nói thẳng, ví dụ "đừng hỏi, cứ làm theo đề xuất" hoặc "dừng ở mỗi điểm duyệt".

## Phiên dài: đóng gói và làm tiếp

Một tập dài làm qua nhiều phiên chat. Cuối phiên, nói **"đóng gói"**. Claude sẽ:

1. Ghi `HANDOFF.md` (trong thư mục phim, hoặc thư mục spec): việc đã xong, việc đang dở, lệnh kế tiếp, các bẫy đã gặp.
2. Lưu những quyết định lâu dài của bạn vào bộ nhớ.
3. Nhắc bạn gõ `/clear` (đổi việc) hoặc `/compact` (cùng việc).

Phiên sau, nói "làm tiếp phim <tên>": Claude đọc `HANDOFF.md` và chạy tiếp từ đúng chỗ dừng.

## Theo dõi việc của chat trên app

Khi app đang chạy, mỗi việc Claude mở trong chat (`job …`) hiện ở trang **Jobs** của app. Bạn xem từng bước, xem ảnh và video nháp, và bấm duyệt trên app thay vì gõ trong chat. Phim xong được chép vào kho phim của chủ xưởng.

## Agent bên ngoài: token, MCP, API docs

Một agent khác (Claude Code trên máy khác, script, hay app khác) cũng làm việc được với xưởng:

1. Trong app, mở **Your account › API tokens**, tạo một mã. Chọn quyền *may spend* nếu agent được phép dùng lượt phim. Mã chỉ hiện một lần.
2. Mở khung **For agents** ngay dưới đó để chép sẵn địa chỉ, header và lệnh kết nối.
3. Với Claude Code, thêm máy chủ MCP của xưởng:

```sh
claude mcp add --transport http film-studio http://127.0.0.1:<cổng>/api/mcp --header "Authorization: Bearer fs_…"
```

Agent có sẵn các công cụ `make_film`, `learn_style`, `get_job`, `answer_review`, `film_download_url`, và `list_operations` / `api_request` cho mọi lệnh khác.

4. **API docs** (mục cuối menu của app) là tài liệu đầy đủ của API: các nhóm theo menu của app, mô tả từng lệnh, ai được gọi, lệnh nào tốn lượt (đánh dấu **[Paid]**), cách xử lý lỗi, cách gửi lại an toàn bằng `Idempotency-Key`. Agent đọc bản JSON ở `/api/v1/openapi.json` với cùng mã.

Luật cho agent: hỏi người dùng trước mọi lệnh tốn lượt hoặc khởi động Claude; phim chạy nhiều phút nên hỏi lại trạng thái việc thay vì chờ; khi việc chờ duyệt thì đưa câu hỏi cho người dùng, không tự quyết thay.

Agent ở máy khác cần địa chỉ thật của xưởng qua HTTPS. App desktop chỉ mở ở `127.0.0.1`.

## Đọc tiếp

- [Dùng app](03-dung-app.md)
- [Làm một video](05-lam-mot-video.md)
