# App, hướng dẫn người dùng, bộ cài

Chi tiết cho agent, tách từ `CLAUDE.md` gốc (specs/094). Luật chung vẫn ở `CLAUDE.md`. Tính năng mới của phần này thì thêm dòng ở đây.

### Hướng dẫn cho người dùng (specs/057)
- `docs/guide/NN-<bài>.md` (tiếng Việt): làm việc với agent, dùng app, học một kênh, làm một video, video Remotion, quy trình tập dài như `thousand-days`, cập nhật app desktop. Trang Guide của app hiện đúng các tệp này. Người dùng hỏi "làm … thế nào" thì đọc bài liên quan trước; đổi quy trình thì sửa bài tương ứng (`tests/online/test_guide.py` chặn lệnh hay link không còn).

### Chạy app trên máy (specs/014, nền cho app desktop)
- `sh bin/studio app start` chạy cả xưởng (giao diện, proxy, worker) trên máy này, không cần Docker, rồi in `URL: http://127.0.0.1:<cổng>`. Dữ liệu nằm ở `~/.local/share/claude-utube` (đổi bằng `--data`), không ghi vào thư mục dự án. Lần đầu mở: tạo chủ xưởng, rồi đăng nhập tài khoản Claude của chính người dùng ở AI accounts.
- `app status` · `app stop` (còn việc đang chạy thì từ chối, `--force` để dừng) · `app models` (tải mô hình Whisper) · `app import` (chép `films/`, `my-styles/`, `channels/` của dự án vào app) · `app reset-password [email]` (chủ xưởng quên mật khẩu, specs/090; app không gửi link qua email).
- Khi app đang chạy, việc của luồng làm phim bằng chat (`job …`, `review …`) ghi vào sổ việc của app: xem và duyệt trên app; phim xong được chép (hard link) vào kho của chủ xưởng.

### App desktop, bộ cài, license, Client (specs/015–018)
- 015: vỏ Electron trong `desktop/`, chỉ gọi `sh bin/studio app …` (macOS chạy thẳng, Windows qua WSL2). 016: bộ cài chứa sẵn phần lõi. 017: máy chủ license `tools/license/`, lease Ed25519, tự cập nhật. 018: chế độ Host/Client, ghép đôi bằng mã một lần.
- Tự cập nhật (specs/059): máy Host tải bản mới từ GitHub Releases bằng token của chủ xưởng (khay › Updates…, mã hoá, chỉ trên Host) hoặc tệp chép tay vào thư mục releases; Client lấy qua cổng chia sẻ. Không cần máy chủ license.
- Chi tiết (lệnh chạy khi phát triển, test, phát hành, khoá) ở `desktop/CLAUDE.md`. Khoá riêng ký license **không bao giờ** vào repo hay vào chat.
