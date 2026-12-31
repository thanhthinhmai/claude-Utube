# Cập nhật app desktop

Cho máy chính của xưởng tự lấy bản mới từ GitHub, rồi các máy trong nhóm lấy từ máy chính. Làm một lần, khoảng 5 phút.

## Cách hoạt động

- **Máy chính (Host)** là máy chạy xưởng. Bạn đưa cho nó một GitHub token chỉ đọc được bản phát hành của repo `claude-Utube`. Máy chính tự kiểm bản mới 30 giây sau khi mở, rồi cứ 4 giờ một lần, tải về thư mục **releases** của nó.
- **Máy trong nhóm (Client)**, tức máy chọn *Connect to a studio*, lấy bản mới từ máy chính. Máy trong nhóm không cần token.
- **Windows**: bản mới tải ngầm, rồi tự cài khi bạn thoát app, hoặc ngay khi bấm **Restart to update (phiên bản)** trên khay. Phim, phong cách, tài khoản và ghép đôi vẫn giữ nguyên.
- **macOS**: app báo có bản mới, bấm **Open** để mở bộ cài, rồi kéo claude-Utube vào Applications. App chưa ký số nên không tự thay được.
- App không bao giờ cài bản cũ hơn bản đang chạy, và không cài tệp nào sai kích thước hay sai mã kiểm (SHA-256).

## License key

Từ bản phát hành có bật license, máy chính hỏi **license key** ở lần mở đầu, kể cả máy đang dùng vừa lên bản đó. Chủ xưởng tạo key ở trang quản lý license và gửi cho người dùng; mỗi key dùng được cho số máy đã đặt. Máy trong nhóm (Client) không cần key. App tự gia hạn khi có mạng, và chạy được tối đa 7 ngày khi mất mạng.

## Tạo token (một lần)

1. Mở GitHub → ảnh đại diện → **Settings** → **Developer settings** → **Personal access tokens** → **Fine-grained tokens** → **Generate new token**.
2. **Token name**: ví dụ `claude-Utube updates`. **Expiration**: tuỳ bạn (hết hạn thì app báo, bạn tạo token mới).
3. **Repository access**: *Only select repositories* → chọn `claude-Utube`.
4. **Permissions** → **Repository permissions** → **Contents**: *Read-only*. Không cần quyền nào khác.
5. Bấm **Generate token**, chép token (bắt đầu bằng `github_pat_`).

## Đưa token cho máy chính

- Lúc cài đặt: ở màn hình thiết lập, mở mục **GitHub update token**, dán, bấm **Save the token**.
- Sau này: chuột phải biểu tượng trên khay → **Updates…** → dán vào ô token → **Save**. App kiểm ngay.

Token được mã hoá và chỉ nằm trên máy chính. Nó không hiện lại, không vào log, không gửi cho máy trong nhóm, phần lõi xưởng hay agent. Muốn đổi thì dán token mới; muốn bỏ thì bấm **Remove the token**.

Cửa sổ **Updates…** cho biết phiên bản đang chạy, bản mới nhất trong thư mục, lần kiểm cuối và lỗi nếu có. Thường gặp:

| Báo | Làm gì |
|---|---|
| *GitHub refused the update token: it is wrong or has expired* | Tạo token mới, dán lại |
| *There is no release … or the update token cannot read that repository* | Kiểm token có chọn đúng repo `claude-Utube` và quyền Contents |
| *GitHub cannot be reached right now* | Mạng chập chờn; app tự thử lại sau |

## Không dùng token: chép tay

1. Vào trang Releases của repo trên GitHub, tải `release.json` và bộ cài (`claude-Utube-Setup-<bản>.exe`, `claude-Utube-<bản>-arm64.dmg`) của bản mới nhất.
2. Khay → **Updates…** → **Open releases folder**, chép các tệp đó vào.
3. Bấm **Check now**. Phải có `release.json`; thiếu nó thì app bỏ qua các tệp.

## Cài app cho máy mới

Máy mới cài bằng tay một lần: chủ xưởng lấy bộ cài trong thư mục releases (khay → **Updates…** → **Open releases folder**) hoặc trên trang Releases của repo, đưa cho người dùng. Cài xong, chọn **Connect to a studio** rồi ghép đôi bằng mã chủ xưởng đưa (khay → **Share with my team…** → **Add a computer**). Từ đó máy tự cập nhật.

## Bản 0.3.3 trở về trước

Các bản này chưa có chỗ nhập token, nên phải cài tay một lần bản đầu tiên có tính năng này (0.3.4 trở đi). Từ đó trở đi app tự cập nhật.
