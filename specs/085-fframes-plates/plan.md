# Implementation Plan: Nền Blender cho phim Remotion vẽ bằng fframes

**Branch**: `085-fframes-plates` | **Mức**: Đầy đủ | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Contracts**: [plates.md](contracts/plates.md) | **Quickstart**: [quickstart.md](quickstart.md)

## Tóm tắt
Lệnh mới dựng nền bằng Blender rồi ghi số liệu máy và mã ảnh vào `episode/plates.ts`. Vì đó là code của phim, cơ chế băm theo khai báo có sẵn tự làm cũ đúng shot và bảng dùng nó. `<Plate>` đặt nền và nhân vật theo cùng một máy quay. `studio-ff` nhận danh sách ảnh của từng lượt vẽ.

Mô hình dữ liệu nằm trong contracts (tệp, khai báo, job), nên không có `data-model.md` riêng.

## Constitution Check
- **VII cần sửa (4.5.0), quyết định E.** Câu "Phim trang web (cả hai dạng) chỉ dùng một bộ máy, không trộn" thêm: "Riêng phim Remotion được dùng **ảnh nền** do Blender dựng từ code của phim; nhân vật, chữ và đồ vật cử động vẫn do code của phim vẽ. Phim Remotion không có shot Blender trọn vẹn và không có shot After Effects."
- Vẫn ba bộ máy. fframes ghim 1.5.0, không sửa. Chỉ dựng bằng GPU, cả Cycles. Không thêm thư viện. Không đụng `lib/`.

## Thay đổi
| Phần | Tệp | Việc |
|---|---|---|
| Nạp ảnh | `tools/fframes/src/main.rs`, `ff.py` | Mỗi clip có danh sách `images` riêng; nạp trước clip, thả sau clip (không `Box::leak` như demo); lỗi ảnh là mã 2, giữ tên ảnh |
| Kiểm ảnh | `tools/remotion/plates.py` (mới), `engine.py`, `ffcompare.py` | Kiểm tệp **trước khi rẽ** sang fframes hay Remotion: có tệp, mở được, đúng cỡ, đúng sha, đủ khung, trong thư mục phim, không qua liên kết ra ngoài. `ffcompare` gọi thẳng `ffpath.videos` nên cũng gọi phép kiểm này. Khung nào dùng ảnh nào: đường fframes kiểm từ kết quả Node, trước `studio-ff`; đường Remotion chỉ biết lúc vẽ |
| Đường fframes | `ffpath.py`, `svg/tosvg.mjs`, `svg/entry.tsx` | Node trả về mọi `href` của từng khung. Dừng và nêu shot khi `href` không thuộc nền nào, hoặc thuộc góc máy mà cơ chế băm không thấy shot đó dùng (tên ghép lúc chạy). Đưa `renderToStaticMarkup` vào trong `try` để lỗi nêu đúng khung. Chép ảnh sang Windows; clip vượt trần ảnh thì chia clip con rồi nối không mã hoá lại |
| Đoạn vẽ | `fixer.py` | `parts()` và `_range_plan` giữ nguyên, **không** phụ thuộc số ảnh. Khi mép đoạn không phải khung khoá của video cũ (video ghép từ các phần), `fix` lấy các đầu shot đang là khung khoá làm mép, thay vì mã hoá lại cả phim |
| Thành phần nền | `kit/plate.tsx` (mới) | `<Plate>`, `at()`; ở đường Remotion giữ khung đến khi ảnh tải xong |
| Giữ mã băm phim cũ | `film.py` | `kit_files()` chỉ tính `plate.tsx` khi phim nhập nó, như `CAM`, `FOLLOW`, `WALK`; tên khai báo của `plates.ts` không vào phần dùng chung |
| Lệnh dựng nền | `cli.py`, `tools/blender/views.py` (mới), `tools/blender/sets/` (mới: `entry.py`, `diorama.py`) | Đặt ngoài `tools/blender/kit/`, vì khoá chạy tiếp của phim AE băm mọi tệp trong thư mục đó. Chạy và kiểm riêng cho góc máy. Không sửa `entry.py`, `core.py` của kit Blender, vì chúng nằm trong mã phiên bản của mọi shot Blender phim AE |
| So sánh | `ffcompare.py` | Hiện điểm SSIM đã làm mờ cho 20 khung có nền (SC-002) |
| Chép phim, mẫu | `tools/filmcheck/appsync.py`, `cli.py`, `templates.py` | Mang theo `blender/`; `film push --code` cho phim chưa có video, cùng luật từ chối; ảnh nền không còn dùng được xoá cả ở bản trên app; lưu mẫu từ phim có nền thì từ chối |
| Test giả | `tests/remotion/fffake.py` | Nhận `images` |
| Tài liệu | hiến pháp, `CLAUDE.md`, `tools/{fframes,remotion}/CLAUDE.md`, `tools/CLAUDE.md`, `docs/guide/`, skill `film-make` | FR-014 |

## Ảnh đổi thì cái gì cũ
| Góc máy đổi được dùng ở | Mất duyệt / vẽ lại |
|---|---|
| Một shot (thẳng, hoặc qua hàm trong tệp phụ) | Animatic, Camera, Actions, Board, Video của shot đó; đoạn vẽ chứa nó |
| Bảng Design | Bảng đó |
| `parts.tsx`, `index.tsx` | Không được phép: xưởng dừng và nêu tên góc máy. Mã băm của shot không theo từ hai tệp này sang `plates.ts`, nên ảnh đổi mà không shot nào bị cũ (thấy khi làm T007) |

Bước nào đang tính cũ bằng cách khác (Actions) thì test ở giai đoạn 4 xác nhận.

## Nền trong quy trình trên app
- **Design (Sets)**: chỉ cần nền tĩnh. Góc máy sẽ chạy theo khung thì tạm dùng khung đầu; khi góc đó thành nền theo khung, bảng dùng nó phải duyệt lại. Muốn tránh thì khai một góc tĩnh riêng cho Design.
- **Sau Voice và Animatic** (độ dài shot đã chốt): chủ xưởng kéo phim về, dựng nền theo khung từ chat, `film push --code`, rồi việc trên app đi tiếp. Đây là một bước tay. Thu lại giọng thì `--status` nêu góc máy bị thiếu khung.
- **Camera**: đo phần đẩy 2D như phim phẳng hiện nay; không đọc máy của Blender ở bản đầu.

## Thứ tự
0. **Khoá mã băm phim cũ**: ghi mã của các phim hiện có (`kit_hash`, `reuse_key`, chữ ký, băm Design, phiên bản shot Blender của phim AE) thành test, trước khi sửa gì. Phim thật không vào git, nên bộ test dùng một phim giả; phim thật đối chiếu trên máy chủ xưởng.
1. **Nạp ảnh và trần bộ nhớ (cổng)**: `images` trong `studio-ff`, build vào thư mục riêng, đo hai ca của SC-004 để chốt trần (dự kiến 2 GB mỗi lượt) và xem bộ nhớ GPU có được trả lại giữa các clip không. Không đạt thì dừng và báo.
2. **US1**: `plates.py`, kiểm ảnh, `<Plate>`, chia clip con, phép đo chỗ đứng (SC-008). Dùng `plates.ts` chuyển từ ảnh có sẵn của demo. Thử Board, shot bắt đầu giữa chừng, chiếu ngược; so với Remotion.
3. **US2**: bộ chạy góc máy, kiểm GPU cho Cycles, kit diorama, lệnh `remotion plates`, 14 góc máy của demo.
4. **US3**: sửa một ảnh, kiểm từng bước mất duyệt đúng chỗ, ghép từng khung, sửa trên video ghép từ các phần.
5. Chép phim sang app, gồm phim chưa có video.
6. Ba shot thật từ Design đến video (SC-001), tài liệu, mọi bộ test.

Sau khi duyệt: `/speckit-tasks`, `/speckit-analyze`, rồi mới viết code trong worktree riêng.

## Test
| Yêu cầu | Test |
|---|---|
| FR-010, SC-006 | Mã băm của phim không nền giống hệt bản ghi ở bước 0 |
| FR-002, FR-003 | Board, Design, video; `t0 ≠ 0`; chiếu ngược; `t` ngoài khoảng |
| FR-005, SC-005 | Mười lỗi ảnh, chạy trên cả hai đường vẽ; chương trình vẽ không được gọi |
| FR-006, SC-004 | Chia clip con theo dung lượng (giả), và đo thật; đổi góc máy tĩnh thành theo khung không làm dời ranh giới đoạn vẽ |
| FR-004, SC-008 | Cảnh Blender có mốc biết trước, so tâm mốc với `at()` |
| SC-002 | `ffcompare` trên 20 khung có nền |
| FR-007, FR-008, SC-003 | Đổi sha một góc máy: đúng shot, bảng, đoạn vẽ; `framemd5` ngoài đoạn không đổi. Thêm hoặc bỏ một góc máy: không shot nào khác bị cũ. Tên góc ghép lúc chạy: dừng. `fix` trên video `--from-parts`: vẫn ghép nguyên khung |
| FR-009 | Đổi một góc chỉ dựng góc đó, thử trên đúng ví dụ trong contracts; Cycles không có GPU thì mã 3; trong việc của app thì mã 3 |
| FR-011, FR-012 | `film push/pull` mang đủ tệp; `push --code` khi chưa có video, và bị từ chối khi app có sửa chưa kéo về; lưu mẫu bị từ chối |
| Phim AE | Phiên bản shot Blender và khoá chạy tiếp không đổi |

## Rủi ro
- **Bộ nhớ GPU chưa đo**: bước 1 là cổng. GPU không trả bộ nhớ giữa các clip thì mỗi lượt nạp thành một tiến trình riêng.
- **Chương trình fframes cũ bị từ chối sau khi gộp**: build lại trên máy chủ xưởng ngay lúc gộp, khi không có phim đang vẽ. App đang chạy trên máy chủ xưởng dùng thẳng code của thư mục dự án này: sửa `main.rs` ở đây là app ngừng vẽ nhanh ngay, chưa cần gộp. Vì vậy **bắt buộc** làm trong worktree riêng, thư mục Windows riêng. Lúc gộp: không có phim đang vẽ, đổi code, build, khởi động lại app. Máy khác cần bộ cài mới (quyết định F).
- **Nền theo khung nặng khi chép sang app**: 90 ảnh cho 3 giây, mà `film pull` gọi mỗi tệp một lần. In dung lượng và số tệp trước khi chép; chậm quá thì gói thành một tệp tar như `push`.

## Complexity Tracking
Không thêm bộ máy hay thư viện. Hai tệp Python mới có lý do: `plates.py` vì hai đường vẽ cùng cần một phép kiểm, `tools/blender/views.py` vì bộ chạy cũ gắn với phim AE (id `S12`, `timing.json`, `shot(k)`).
