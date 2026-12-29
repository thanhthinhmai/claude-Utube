# Dùng app

Mỗi trang của app dùng để làm gì, cách duyệt một việc, ghi chú từng shot và nhờ Claude sửa phim.

## Mở app

- **App desktop**: mở như mọi ứng dụng. App tự chạy xưởng bên trong.
- **Trên máy phát triển**: `sh bin/studio app start`, rồi mở địa chỉ `URL: …` lệnh in ra. `sh bin/studio app status` xem trạng thái, `sh bin/studio app stop` tắt (còn việc đang chạy thì app từ chối, thêm `--force` để tắt hẳn).
- Dữ liệu của app nằm ở `~/.local/share/claude-utube`, không nằm trong thư mục dự án. Muốn đưa phim, phong cách và kênh của dự án vào app: `sh bin/studio app import`.

## Đăng nhập và mật khẩu

- Quên mật khẩu: nhờ chủ xưởng đặt mật khẩu mới ở **Settings** → **Users** → menu của bạn → **Reset password**. App không gửi link qua email.
- Chủ xưởng quên mật khẩu: trên máy chạy xưởng, gõ `sh bin/studio app reset-password` rồi nhập mật khẩu mới hai lần. App đang chạy vẫn gõ được. Có nhiều chủ xưởng thì ghi thêm email: `sh bin/studio app reset-password <email>`.
  App cài từ bộ cài Windows: mở PowerShell, gõ `wsl -d ClaudeUtube --cd /home/studio/claude-Utube -- sh bin/studio app reset-password`.
- Tự đổi mật khẩu: bấm tên mình → **Your account** → **Password**. Trình duyệt đang dùng vẫn đăng nhập, các trình duyệt khác bị đăng xuất.
- Nhập sai 5 lần thì phải chờ, tối đa 15 phút; trang đăng nhập ghi còn bao nhiêu phút.

Lần đầu: tạo tài khoản chủ xưởng, rồi vào **AI accounts** đăng nhập tài khoản Claude (gói Pro hoặc Max) của bạn. Mọi việc của xưởng chạy bằng tài khoản này.

## Các trang

| Trang | Dùng để |
|---|---|
| **Jobs** | Mọi việc đang chạy và đã xong: làm phim, học phong cách, sửa phim. Số đỏ cạnh tên là số việc đang chờ bạn duyệt |
| **New film** | Đặt làm một phim: chọn kênh hoặc phong cách, viết ý tưởng, độ dài. Phim Remotion có ô chọn nhân vật phẳng trong bối cảnh 3D ([Video Remotion](06-video-remotion.md)). Tốn 1 lượt phim |
| **Learn a style** | Học phong cách từ một kênh YouTube hoặc từ video của bạn. Tốn 1 lượt học |
| **Channels** | Hồ sơ kênh: đề tài, khán giả, phong cách, giọng, luật riêng, bài học; chấm và chọn đề |
| **Films** | Phim đã xong: xem, ghi chú từng shot, nhờ Claude sửa, tải gói đăng |
| **Library** | Phong cách có sẵn của thư viện |
| **My styles** | Phong cách bạn đã học và các template phim Remotion |
| **Cast** | Kho nhân vật đã duyệt của mỗi kênh (phim After Effects) |
| **Measurements** | Số đo khung hình của các bộ video mẫu đã học |
| **API docs** | Tài liệu API cho agent và script (xem bài [Làm việc với agent](02-lam-viec-voi-agent.md)) |
| **Guide** | Các bài hướng dẫn này |
| **AI accounts** | (chủ xưởng) Đăng nhập tài khoản Claude, thứ tự dùng |
| **Settings** | (chủ xưởng) Cài đặt chung, người dùng, mức dùng Claude, worker, mã API của mọi người, bài học chung |

## Theo dõi và duyệt một việc

Mở một việc ở trang **Jobs**. Trang việc có:

- **Các bước** (Script, Voice, Shots, Mix…), bước nào xong, bước nào đang chạy, và dòng log mới nhất.
- **Done so far**: những gì đã làm ra, gồm kịch bản, ảnh storyboard, video nháp và tiếng.
- **Điểm duyệt**: khi việc dừng ở một điểm (ví dụ kịch bản, nhân vật, máy quay, animatic), app hiện nút **Approve**, **Revise** (kèm ghi chú) hoặc **Stop**. Bạn có thể sửa ngay trên trang (sửa chữ kịch bản, đổi giọng, chọn phương án máy quay) trước khi duyệt.

Bật thông báo của trình duyệt để biết ngay khi có việc chờ duyệt.

## Ghi chú từng shot và Fix with Claude

Trên trang một phim ở **Films**:

1. Bấm **Shot notes**. Xem phim, dừng ở shot cần sửa, viết ghi chú (có thể dán ảnh minh hoạ).
2. Bấm **Fix with Claude**. App tạo một việc `fix`: Claude đọc ghi chú, chỉ sửa và dựng lại các shot đó, rồi ghép lại theo khung.
3. Xem bản mới. App luôn giữ một bản trước để so sánh.

Bản phim trên app chỉ được thay bằng bản mới khi bạn duyệt. Trong chat, việc này là lệnh `film replace`.

## Mã API và agent

**Your account › API tokens**: tạo mã cho agent hoặc script, đặt số lệnh mỗi phút, hạn dùng, có được dùng lượt phim không. Mỗi lần dùng mã được ghi lại để bạn xem. Thu hồi bất cứ lúc nào.

## Đọc tiếp

- [Học phong cách của một kênh mới](04-hoc-kenh-moi.md)
- [Làm một video](05-lam-mot-video.md)
