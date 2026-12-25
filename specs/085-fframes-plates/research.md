# Research (2026-12-25, sửa sau hai lần phản biện độc lập)

## R1. fframes nhận ảnh thế nào
- fframes 1.5.0 chỉ vẽ ảnh đã nạp trước vào kho của nó (`with_image(tên, dữ liệu)`), tìm theo `href` của `<image>`. Ảnh nhúng thẳng (`data:`) bị bỏ qua, không báo lỗi. Nguồn: thử ở demo.
- **Chọn**: job JSON có danh sách ảnh (tên và đường dẫn), `studio-ff` nạp đúng danh sách đó. Bản riêng của demo nạp cả thư mục: sai với phim dài.
- Demo đã chạy được cách này: 906 khung, 59 ảnh (18 MB trên đĩa), phần vẽ 5,7 s (bản tiếng Việt, `film_vi.py`; bản tiếng Anh 894 khung).
- `href` không có trong kho bị bỏ qua, không báo lỗi (`usvgr`, `parser/image.rs`). Vì vậy xưởng phải tự kiểm mọi `href` trước khi gọi `studio-ff`.

## R2. Bộ nhớ
- `ImageData::new_from_bytes` giải nén ngay thành RGBA và giữ đến hết lượt (đọc trong mã nguồn `fframes-media-1.5.0/src/images.rs`). Một ảnh 1920×1080 ≈ 8,3 MB.
- Nền rộng 1,15 lần (2208×1242) ≈ 11 MB. 300 ảnh ≈ 3,3 GB RAM. Phần chiếm trên GPU **chưa đo**.
- Xưởng không vẽ cả phần 45–90 giây một lần: mỗi đoạn vẽ khoảng 300 khung là một tiến trình (`engine.PART`, `fixer.parts`). Hai ca nặng thật là lệnh sửa (gửi mọi đoạn trong một lượt) và lô Board (5 ảnh mỗi shot; 315 shot là 1 575 ảnh, tới khoảng 17 GB nếu mọi nền đều chạy theo khung).
- Trần 2 GB chứa khoảng 186 ảnh 2208×1242, tức 6,2 giây. Xưởng cho shot dài tới 12 giây, nên trần không được làm dừng shot.
- **Chọn**: ảnh nạp và thả theo từng clip. Clip vượt trần chia thành clip con, nối lại không mã hoá lại. Đo hai ca trên để chốt trần và xem GPU có trả bộ nhớ không.
- **Kết quả cổng T005 (2026-12-25, RTX 5060 8 GB, chỉ `studio-ff`, ảnh giả 2208×1242 khác nhau mỗi khung): đạt.** Trần chốt 2 GB (186 ảnh).

| Ca | Clip con | Vẽ | RAM cao nhất | GPU trước / cao nhất / sau (MiB) |
|---|---|---|---|---|
| Sửa 6 đoạn, 1 860 khung, có shot 360 khung | 12 | 20,3 s | 2,64 GiB (private 3,04) | 2 380 / 2 873 / 2 381 |
| Lô Board 1 500 ảnh | 9 | 32,1 s | 2,62 GiB (private 2,65) | 2 400 / 2 499 / 2 382 |
- **Đã bỏ**: khép đoạn vẽ sớm khi ảnh chạm trần. `fix` tính lại ranh giới đoạn mỗi lần (`fixer.py`, `parts(doc)`), nên một góc máy đổi từ tĩnh sang theo khung sẽ dời ranh giới. Video cũ không có khung khoá ở chỗ mới, `splice` mã hoá lại cả phim.

## R3. Bộ đổi SVG
- `tosvg.mjs` giữ nguyên `<svg>` bên trong, nên `<image href>` đi qua được. `<img>` của HTML bị chặn: giữ chặn, và báo dùng thành phần nền của bộ dựng.
- Ở đường Remotion (Chrome), `<image>` có thể chụp khung trước khi ảnh tải xong. Thành phần nền phải báo Remotion chờ ảnh.

## R4. Biết ảnh nào đổi
- `shot_hashes` băm từng shot cùng mọi khai báo nó dùng trong các tệp phụ của `episode/` (specs/054). Băm Design dùng cùng cơ chế.
- **Chọn**: ghi mỗi góc máy thành một khai báo trong `episode/plates.ts`, có mã ảnh bên trong. Ảnh đổi thì khai báo đổi, và mọi mã phía sau (shot, Design, `film_hash`, gói code, thư mục `.parts`) đổi theo đúng chỗ. Tiền lệ: `follow.tsx` cũng do lệnh sinh ra.
- **Đã bỏ**: `plates.json` riêng. Tệp đó không nằm trong mã nào: ảnh mới sẽ ghép với số liệu máy cũ, và lượt vẽ dở sẽ dùng lại đoạn vẽ từ nền cũ.
- Thêm một tệp vào `kit/` làm đổi `kit_hash` của **mọi** phim: lần sửa kế tiếp vẽ lại cả phim và Design mất duyệt. Phải loại `plate.tsx` khi phim không nhập nó, như `kit/cam/`.

- Bẫy 3: băm theo khai báo chỉ thấy tên viết nguyên. Đã chạy thử `film._words`: `P.street_wide` và `P['street_door']` được nhận ra, ``P[`street_${k}`]`` thì không, nên ảnh đổi mà shot vẫn "mới". **Chọn**: so `href` thật của từng khung với các góc máy mà shot được thấy là có dùng, lệch thì dừng.
- Bẫy 1: `helpers()["shared"]` chứa danh sách **tên** mọi khai báo (`film.py`, dòng `names …`), nên thêm hay bỏ một góc máy sẽ làm cũ cả phim. **Chọn**: tên trong `plates.ts` không vào danh sách đó. Phim không có `plates.ts` thì chuỗi băm không đổi.
- Bẫy 2: phần đầu `shots.tsx` (các dòng `import`) nằm trong `reuse_key`, nên thêm tên vào `import { … }` làm vẽ lại cả phim. **Chọn**: `import * as P from './plates'`, dòng này không đổi khi thêm góc máy. Bộ tách từ vẫn nhận ra `street_wide` trong `P.street_wide`.

## R4a. Ghép sau `master --from-parts` (lỗi có sẵn)
- `_range_plan` đếm đoạn vẽ lại từ đầu mỗi phần duyệt, còn `parts(doc)` đếm từ khung 0. Với quy trình mặc định của app, mép đoạn không trùng khung khoá, nên lần `fix` đầu tiên mã hoá lại cả phim.
- **Chọn**: khi mép đoạn không phải khung khoá, lấy các đầu shot đang là khung khoá trong video cũ. Không cần thêm bản ghi, dùng được cho phim đã dựng. Khung khoá do bộ mã hoá tự chèn có dùng làm mép được không thì test ghép từng khung sẽ xác nhận.

## R4b. Đồng hồ của shot
- Shot nhận `t` từ `Episode`. `t` có thể bắt đầu khác 0, chạy nhanh chậm hoặc ngược (`clockAt`). Trên Board, `useCurrentFrame()` là số thứ tự shot. Vì vậy `<Plate>` nhận `t`, không tự hỏi khung.

## R5. Dựng nền bằng Blender
- Đã có `tools/blender/` (cầu nối, kiểm GPU, `kind: plate`) nhưng chỉ cho phim `"ae"`, một ảnh mỗi shot, không xuất số liệu máy.
- Bộ chạy đó chỉ nhận id kiểu `S12`, cần `timing.json` của AE và hàm `shot(k)`. Phép kiểm GPU của nó dành cho EEVEE, không bắt được Cycles rơi về CPU.
- `entry.py` và `core.py` nằm trong mã phiên bản của mọi shot Blender (`blender/uses.py`): sửa chúng thì phim AE phải dựng lại.
- Trong việc của app, lệnh Blender đi đường từ xa, mà proxy và app chưa có cầu nối Blender (specs/038 T053–T059 chưa làm).
- **Chọn**: bộ chạy riêng cho góc máy, dùng lại cấu hình và cách gọi Blender (`config.py`). Kiểm Cycles có thiết bị GPU trước khi dựng. Trong việc của app thì từ chối.
- Cách dựng của demo (Cycles, tông màu mềm, không viền; `base.py`) chuyển thành `tools/blender/sets/`, **ngoài** `tools/blender/kit/`: `local.run_key` băm mọi tệp trong `kit/`, thêm tệp ở đó làm lượt Blender dở của phim AE không chạy tiếp được. Script của phim vẫn bị cấm `import`.
- Demo phải chỉnh gamma 1,2 và độ đậm màu 0,96 sau khi dựng. Bước này đưa vào lúc xuất ảnh để không còn chỉnh tay.

## R6. App và bộ cài
- Sửa `main.rs` làm `src_hash` đổi, nên chương trình cũ bị coi là cũ và **mọi phim fframes** (kể cả phim không có nền) dừng cho đến khi build lại. Build tay trên máy chủ xưởng là đủ. Máy khác cần bộ cài mới.
- Worker của app đang chạy từ chính thư mục dự án này (đã kiểm tiến trình), nên sửa `main.rs` ở đây có tác dụng ngay với app.
- Không build đè khi có phim đang vẽ. Phát triển trong worktree và thư mục Windows riêng, như specs/084.
