# HANDOFF: 085 nền Blender cho phim vẽ bằng fframes

Nhánh `085-fframes-plates` (từ main f90ca11), worktree `/home/thinhmt/claude-Utube-085`. Hiến pháp 4.5.0 và tài liệu đã được chủ xưởng duyệt 2026-12-25. Phát hành bộ cài: hoãn.

## Đã xong
T001–T032, trừ phần `ffcompare` của T013. Lệnh mới: `remotion plates <phim>` (dựng góc máy khai trong `films/<phim>/blender/*.py`, ghi `episode/plates.ts`), `film push --code`. Trong shot: `<Plate view={P.ten} t={t}>…</Plate>` và `at(P.ten, t, x, y, z)`.

## Tiêu chí
| | Kết quả | Bằng chứng |
|---|---|---|
| SC-001 | đạt, trừ các lần duyệt | 14 góc của demo dựng lại bằng lệnh xưởng, 9 phút 18 giây, lệch trung bình 0,8–1,9/255. Phim `round-head-test` (3 shot, dàn nhân vật của demo) qua Design, Animatic, Camera, Actions, Board. Không ghi lần duyệt nào, nên video được vẽ trên bản sao `round-head-long` tắt workflow; các phần được vẽ bằng gọi thẳng hàm, chưa qua cổng duyệt của `remotion part` |
| SC-002 | **chưa đo** | Chrome mất GPU từ lúc máy khởi động; cần `wsl --shutdown` rồi `remotion ffcompare` |
| SC-003 | đạt | video dựng liền: sửa S2, chỉ khung 0–465 (đoạn vẽ chứa nó) đổi; video ghép từ phần: sửa S3, chỉ 466–865 đổi. Ca tĩnh thành theo khung mới thử bằng bộ vẽ giả (`test_still_becomes_moving`) |
| SC-004 | đạt | RAM cao nhất 2,64 GiB; số chi tiết ở `research.md` |
| SC-005 | đạt | mười kiểu ảnh lỗi bị chặn trước khi vẽ, cả hai đường |
| SC-006, FR-010 | đạt | mã theo dõi của 32 phim thật giống main (4 phim không nạp được ở cả hai bản). 600 khung của `firefly-path-ff`, 3 lượt mỗi bên: main 18,26 giây, nhánh 18,17 giây, `framemd5` giống hệt |
| SC-007 | đạt | mục Test |
| SC-008 | đạt | 70 mốc, lệch nhiều nhất 0,21 px (giới hạn 2) |

## Lỗi có sẵn trên main, sửa ở nhánh này
Trong việc của app, `STUDIO_ROOT` là thư mục việc (không có `tools/`), nên `ffpath.py` không nạp được `ff`: phim fframes nào chạy trong app cũng dừng ở hình đầu tiên (`vay-gio` sẽ gặp). Bài thử: `tests/remotion/test_ffjob.py`.

## Test
`run.sh` 87/87 · remotion 384 · online 303 (2 bỏ qua) · filmcheck 615 (một bài trượt vì đồng hồ, chạy lại đạt; 29 bài đồng bộ/phim chạy lại sau lần sửa cuối) · ui 142 · blender 47 · learn, ae, render 5, license 18 · desktop 59: đều đạt.

## Khi gộp
1. Không có phim nào đang vẽ. 2. Gộp, chuyển cây chính sang main mới. 3. `sh bin/studio fframes build` (mã Rust đổi). 4. Khởi động lại app (web và worker) khi không có lượt Claude nào chạy.

## Bẫy
- Đồng hồ máy này nhảy lùi (đo được −1,34 giây trong 48 giây): bài nào so mốc giờ theo giây có thể trượt ngẫu nhiên (`test_partvideo.test_resent_…`, `test_soundmix.test_cli`). Chạy lại trước khi tìm lỗi trong code.
- `remotion plates` bị từ chối trong việc của app: dựng nền ở cây dự án rồi `film push --code`.
- `fframes fix` vẽ lại cả đoạn chứa shot, không chỉ shot đó.
- Phim không có tiếng thì `render` dừng ở bước master (có từ trước).
- Góc máy không khai chỉnh màu thì được chỉnh mặc định; cảnh nào không muốn thì khai `k.gamma, k.saturation = 1.0, 1.0`.

## Dọn khi xong (đều do phiên này tạo)
Thư mục Windows `ff-085`, các phim thử `plates-test`, `round-head-test`, `round-head-long`, bản chép `firefly-path-ff` trong worktree, `E:\claude-utube-ae\blender\` của các phim thử. Không ghi đè ảnh demo ở `ff/jobs/rh3d-demo/img/`.
