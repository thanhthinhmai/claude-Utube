# Research: Blender trong app

Đo ngày 2026-12-28 trên máy chủ xưởng (WSL2, RTX 5060, Blender 5.3.1). Chỗ nào chưa đo thì ghi rõ.

## R1. Ai mở Blender?

**Quyết định**: phần lõi của app (worker, chạy ngoài hộp cát) mở Blender trực tiếp qua WSL. Việc của Claude chỉ gửi yêu cầu có tên cảnh.

| Cách | Được | Mất |
|---|---|---|
| **A. Lõi mở Blender (chọn)** | Claude không chạm vào chương trình Windows (FR-017). Lõi biết việc nào dừng để tắt Blender (FR-008). Không cần cửa sổ app mở, không cần đổi bộ cài Electron | Thêm một luồng chạy trong worker |
| B. Việc tự mở Blender như đường vẽ nhanh | Ít code nhất | Việc bị giết giữa chừng thì không ai dọn; phụ thuộc hộp cát; sai FR-017 |
| C. Cầu nối qua cửa sổ app (specs/038) | Có hàng đợi và phần gửi | Phần nhận chưa từng được viết. Phải nén và chép hàng GB ảnh qua HTTP; giới hạn hiện có cho mỗi kết quả là 2 GB |

**Số đo**:
- Blender chạy được từ bản Linux của app (`ClaudeUtube`), kể cả trong `bwrap` khoá mạng, ổ chỉ đọc (`--version` trả về 5.3.1).
- `kill -9` tiến trình phía Linux: 4 giây sau tiến trình Blender bên Windows không còn.
- **T001 (đo 2026-12-28)**: dưới lớp lọc lệnh hệ thống của hộp cát Claude Code, mọi chương trình Windows đều hỏng (`WSL ERROR: UtilConnectUnix:524: socket failed 1`). Vì vậy tấm nhân vật do fframes vẽ cũng đi qua lõi, trong cùng yêu cầu. Lỗi này cũng chạm tới các hình fframes khác của việc (specs/083, 084) khi app chạy trong hộp cát: có sẵn từ trước, ngoài phạm vi 087.

## R2. Chia việc giữa Claude và lõi

**Quyết định**: chỉ phần Blender ra ngoài.

1. Trong việc: tính khung, chạy bộ kiểm, viết tấm nhân vật thành SVG (Node; code của phim ở lại trong hộp cát).
2. Lõi: tự lấy bộ dựng của xưởng, chép bối cảnh, dữ liệu khung và SVG từ thư mục của việc sang ổ Windows, vẽ tấm nhân vật bằng fframes rồi chạy Blender. Việc tự đọc ảnh từ chỗ làm việc của chính nó.
3. Trong việc: nhận ảnh, ghi sổ như hiện nay.

**Lý do**: chuỗi hiện có (`stageshots._make`) đã tách đúng ở `draw_set`; 085 tách ở `views._blender`. Chỉ thay hai điểm đó, luật "thế nào là cũ" không đổi (FR-002). Lõi không dùng bộ dựng nằm trong thư mục việc vì Claude có thể sửa nó.

## R3. Truyền ảnh

**Quyết định**: việc và lõi cùng một ổ đĩa Linux nên chép tệp, không gửi qua mạng. Yêu cầu chỉ mang tên; lõi tự suy ra đường dẫn từ mã việc, từ chối liên kết tượng trưng trỏ ra ngoài.

**Đã xét**: gửi gói tar như phim After Effects: chậm hơn và dính giới hạn dung lượng.

## R4. Xếp hàng GPU

**Quyết định**: một khoá chung cho fframes và Blender, app và chat, có thứ tự.

Khoá hiện có (`ff.lock`, specs/082) dùng được làm gốc nhưng thiếu ba thứ:

| Thiếu | Hậu quả | Cách sửa |
|---|---|---|
| Nhận chủ khoá bằng số tiến trình | App chạy ở bản Linux khác hoặc trong hộp cát thì số này vô nghĩa, khoá bị cướp hoặc kẹt | Chủ khoá chạm vào tệp khoá mỗi 5 giây; quá 30 giây không chạm là chủ đã mất |
| Không có thứ tự | Lượt chờ có thể bị vượt mãi | Phiếu chờ theo thứ tự đến |
| Chờ tối đa 10 phút | Phim dài làm việc khác hỏng | Trong việc của app chờ không giới hạn và báo đang chờ; ở chat giữ 10 phút |

Lượt dựng nhả khoá sau khoảng 60 giây chạy khi có người chờ, rồi xếp lại cuối hàng (FR-007). Tệp khoá xuất hiện nguyên vẹn trong một bước (liên kết cứng tới tệp đã ghi xong) và chỉ một tiến trình dọn khoá chết tại một lúc: bản đầu tạo tệp rỗng rồi mới ghi, hai lượt có thể cùng giữ GPU. Trong một lượt vẫn chạy hai Blender cùng lúc như 086 đã đo là nhanh hơn.

**Bộ nhớ (đo 2026-12-28)**: mỗi Blender lấy khoảng 3 GB. Khi Windows hết bộ nhớ, Blender tắt với mã 9 và WSL cũng sập theo. Vì vậy trước mỗi lượt, lõi hỏi Windows còn cấp được bao nhiêu: từ 11 GB thì hai Blender, từ 7 GB thì một, ít hơn thì dừng với mã `memory`. Blender tự tắt mà không báo lỗi thì chạy tiếp một lần bằng một Blender.

## R5. Dừng và chạy tiếp

**Quyết định**: lõi kiểm mỗi giây xem việc còn chạy không; không còn thì tắt đúng các Blender nó đã mở cho yêu cầu đó. Khung đã vẽ nằm lại chỗ làm việc và được dùng tiếp khi cùng dữ liệu (086 đã có luật này). Cảnh xong được ghi sổ ngay.

App chết đột ngột: lần mở sau, lõi đọc sổ yêu cầu, chỉ tắt tiến trình có số và dòng lệnh khớp thư mục chạy của chính nó.

## R6. Chặn code bối cảnh nguy hiểm

Code bối cảnh do Claude viết chạy trong Blender, ngoài hộp cát, với quyền của người dùng Windows. Hiện chỉ cấm `import`; `open()`, `eval()` hay đi vòng qua thuộc tính ẩn vẫn lọt.

**Quyết định**: lõi soi cây cú pháp trước khi chạy và chỉ cho danh sách tên có sẵn an toàn (số học, danh sách, `range`, `min`…) cùng bộ dựng `k`. Cấm: `import`, `open`, `exec`, `eval`, `compile`, `getattr` và họ hàng, mọi tên hay thuộc tính bắt đầu bằng `__`, và thuộc tính của `k` dẫn tới cả thư viện Blender (đọc/ghi tệp, thao tác hệ thống). Việc soi là bước tĩnh ở lõi (`tools/blender/safeset.py`); `entry.py` và `stage.py` không đổi nên mã băm của phim cũ giữ nguyên.

**Giới hạn phải nói thẳng**: đây là lớp chặn chắc cho lỗi và cho code lạ thông thường, không phải hộp cát tuyệt đối như máy ảo. Test có một bộ mẫu lách luật.

**Sau lần soi độc lập ngày 2026-12-28** (mọi mẫu lách luật đều bị chặn), lõi còn làm thêm:
- `scene.json` của việc được viết lại chỉ từ các trường Blender đọc; ảnh phải là thẻ của chính cảnh đó, nên Blender không mở tệp nào khác.
- Bối cảnh chạy từ chat cũng bị soi, vì phim có thể do một việc của app viết. Bối cảnh cần nhiều hơn bộ dựng thì chủ xưởng đọc rồi chạy `sh bin/studio blender trust <phim> <bối cảnh>`; dấu tin gắn với đúng nội dung tệp, đổi một chữ là hỏi lại, và lõi không bao giờ dùng dấu này cho việc của app. Bối cảnh không qua bộ soi cũng không được chép vào kho phim.
- Có trần: 2 yêu cầu mỗi việc, 3 tiến trình vẽ, 30 000 ảnh và 4 MB mỗi yêu cầu, 12 giờ mỗi lần; 10 phút không ra ảnh đầu hoặc 15 phút không ra ảnh kế tiếp thì dừng.
- Khi Windows còn dưới 2,5 GB bộ nhớ, Blender bị đóng trước khi máy sập, rồi thử lại một lần với một Blender. Trước đó, khi thiếu chỗ, xưởng tự trả lại bộ đệm đọc tệp của WSL (`views._give_back`, đo được 6,6 → 15,9 GB trống sau 80 giây).
- Lỗi trả cho việc không chứa đường dẫn của chủ xưởng.

Giới hạn còn lại, chấp nhận: hàm dựng sẵn được phép vẫn có thể ngốn bộ xử lý hay bộ nhớ trong Blender; các trần trên là chỗ chặn.

**Đã xét**: chạy Blender dưới tài khoản Windows riêng: chắc hơn nhưng cần quyền quản trị và khó cài.

## R7. Cấu hình

Việc của app có thư mục nhà riêng nên không đọc được `blender.json` của người dùng. Lõi đọc thay. Chưa đặt chỗ làm việc thì mặc định cạnh chỗ của fframes trong `%LOCALAPPDATA%\claude-utube\blender`; trang Settings cho xem và đổi, có nút thử.

## R8. Phim mới từ app

**Quyết định**: thêm một ô trong New film → Remotion. Phim ghi `film.json → "look": "stage"`; `remotion new --look stage` đặt sẵn một nhân vật, một bối cảnh và một cảnh chạy được để Claude viết tiếp. Dàn nhân vật là của xưởng (đầu tròn, từ demo người dùng đã chọn), không lấy nhân vật của kênh mẫu.

## R9. Nghiệm thu

"Bánh cô Ba" sao thành phim mới trong app, giữ kịch bản, bối cảnh, cảnh và giọng miễn phí; xoá mọi ảnh và video đã dựng để app phải tự làm. Phim gốc ở nhánh 086 không đụng tới.

## R10. Đo thật (2026-12-28, RTX 5060, phim 2 cảnh, 162 ảnh đủ chất lượng)

| Tiêu chí | Kết quả |
|---|---|
| SC-002 | chat với app lệch trung bình 0,0575/255 (cao nhất 14); chat với chat 0,0584 (cao nhất 13): như nhau |
| SC-004 | app 130 s; chat 131, 134, 150 s |
| SC-005 | 0,4 s sau khi dừng không còn Blender nào của việc |
| SC-007 | 5/5 lần hai phim cùng xin GPU đều xong đủ ảnh, cả hai bên đều có lúc chờ (4 lần nháp, 1 lần đủ chất lượng) |
| SC-008 | trạng thái các phim cũ (main, 085, 086) giống từng dòng giữa code main và 087 |

Cả phim "Bánh cô Ba" dựng qua đường của app (proxy, lõi và Blender thật, chưa có Claude): 49 cảnh, 2860 ảnh trong 48 phút, không lỗi, không khung trống, lệch trung bình 0,11/255 so với bản dựng từ chat (phần cao nhất là do so nhầm với bản cũ của S38; so đúng bản thì 0,03).
