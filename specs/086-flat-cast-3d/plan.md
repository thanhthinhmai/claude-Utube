# Implementation Plan: Phim nhân vật phẳng trong bối cảnh 3D, ngang kênh mẫu

**Branch**: `086-flat-cast-3d` | **Mức**: Đầy đủ | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md) | **Contracts**: [stage.md](contracts/stage.md) | **Quickstart**: [quickstart.md](quickstart.md)

## Tóm tắt
Phim vẫn là phim Remotion. Mỗi cảnh 3D được viết bằng code trong `episode/stage/`. Node tính từng khung ra dữ liệu cảnh (máy, người, đồ, tay) và hình từng lớp nhân vật. Bộ kiểm đọc dữ liệu đó và dừng trước khi tốn giờ dựng. fframes vẽ các lớp trong suốt, Blender EEVEE đặt chúng vào bối cảnh, và khung ra được đưa vào phim qua đúng đường ảnh nền của specs/085. Vì vậy chữ, Board, Video theo phần, sửa một cảnh, chép sang app dùng lại cái đang có.

Mô hình dữ liệu nằm trong contracts, không có `data-model.md` riêng.

## Constitution Check
- **VII cần sửa (4.6.0), quyết định A.** Thay "và phim **KHÔNG** có shot Blender trọn vẹn" bằng: "Từ 2026-12-26 (specs/086), phim Remotion được có **cảnh sân khấu**: Blender dựng trọn khung hình từ code của phim, trong đó nhân vật là hình phẳng do code của phim vẽ (fframes) và đứng trong bối cảnh như tấm bìa; chữ và đồ hoạ vẫn do code của phim vẽ đè. Phim Remotion KHÔNG có nhân vật 3D và KHÔNG có shot After Effects." Ghi thêm một dòng lịch sử phiên bản. Chỉ sửa sau khi chủ xưởng duyệt.
- Sửa hiến pháp chỉ cần trước khi viết code trong xưởng (phần B). Phần A làm ngoài xưởng nên chưa đụng tới.
- Vẫn ba bộ máy. Không thêm phần mềm, thư viện, mô hình AI. Chỉ dựng bằng GPU. Không đụng `lib/`.

## Cách giải từng lỗi gốc
| Lỗi gốc | Cách giải |
|---|---|
| Tay cắt thẳng khi ôm: hai tấm phẳng có tay thò trước, cắt nhau trong không gian | **Nhóm chạm nhau**: trong lúc chạm, hai người và đồ giữa họ vẽ chung một tấm, thứ tự lớp khai từng tay. Bộ kiểm tính chỗ hai tấm cắt nhau và dừng nếu phần thấy được bị cắt |
| Tay không ở trên đồ | Đồ khai **chỗ cầm**; cảnh khai `hold(người, tay, đồ, chỗ cầm)`; bộ dựng tay tự tính. Đồ không có người cầm, không có chỗ tựa là lỗi |
| Nối cảnh sai | **Sổ cảnh**: trạng thái đầu/cuối mỗi cảnh, tự lấy từ dữ liệu cảnh chứ không gõ tay hai lần; chỉ khai tay chỗ cố ý nhảy giờ hoặc nhảy nơi |
| Nhảy dáng, thiếu ba phần tư | Bộ động tác có khung trung gian; đầu ba phần tư vẽ tay; phép kiểm so mọi mốc thân giữa hai khung liền nhau |
| Máy quay nghèo | Cảnh mẫu theo ngữ pháp mẫu (qua vai, đi sâu, cao, thấp, tiền cảnh), giới hạn góc lệch của tấm được đo trước |
| Kịch bản yếu ở chốt | Bảng công thức từ video xem trọn; chấm kịch bản trước khi dựng |

## Thay đổi
| Phần | Tệp | Việc |
|---|---|---|
| Bộ nhân vật | `tools/remotion/kit/stage/` (mới): `cast.tsx`, `face.tsx`, `arms.ts`, `acts.ts`, `group.tsx`, `scene.ts` | Chuyển `rig.py` sang TSX: lớp có tên, bốn hướng nhìn, tay hai khúc, miệng, bộ động tác, nhóm chạm nhau, phép chiếu mét ↔ tấm |
| Xuất dữ liệu | `tools/remotion/svg/stage.tsx` (mới) | Chạy từng khung, ra `scene.json` và SVG từng lớp |
| Lệnh | `tools/remotion/stageshots.py` (mới), `cli.py` | `remotion stage <phim> [cảnh…] [--check] [--draft] [--status] [--force]`, chạy tiếp khi đứt, khoá từng cảnh. Tên `stage.py` đã có việc khác |
| Kiểm | `tools/remotion/stagecheck.py`, `stageledger.py` (mới) | FR-005; miễn theo cảnh qua `tiers` như các qc khác, chỉ chủ xưởng |
| Vẽ lớp trong suốt | `tools/fframes/ff.py` | Vẽ trên nền đen và nền trắng rồi trừ ra độ trong (cách của bản thử). **Không** sửa `main.rs`, nên không phải build lại hay phát hành |
| Blender | `tools/blender/sets/stage.py` (mới) | Tấm nhân vật, bóng, vết chạm chân, đèn riêng cho nhân vật, đồ cử động, nước, lửa. Tệp mới không vào khoá của góc máy 085 (sửa danh sách tệp tính khoá cho rõ) |
| Vào phim | `tools/remotion/plates.py`, `film.py`, `kit/plate.tsx`, `tools/filmcheck/tiers.py` | Cảnh sân khấu là một chuỗi ảnh có khoá theo **code của cảnh** (xem "Khoá của một cảnh"). `code_files` và `tiers._rm_files` hiện chỉ đọc tầng ngoài của `episode/`, nên phải đọc thêm `episode/stage/` |
| Đo so mẫu | `tools/remotion/stagegrammar.py` (mới) | SC-005: tính cỡ cảnh, góc máy từ dữ liệu máy quay thật, không cần mô hình |
| Âm thanh | `soundsuggest.py` | Đọc sự kiện có sẵn trong dữ liệu cảnh (chân chạm đất, đồ đặt xuống, giọt rơi) để gợi ý tiếng đúng khung |
| Tài liệu | hiến pháp, `CLAUDE.md`, `tools/{remotion,blender}/CLAUDE.md`, skill `film-make`, `docs/guide/` | FR-016 |

## Thứ tự: chất lượng trước, công cụ sau
**Phần A, ngoài xưởng, không đụng code xưởng**
1. Học trọn 3 video mẫu, ra bảng công thức kể chuyện và dàn cảnh.
2. **Cổng 1, ba điểm khó**: ôm nhau (lại gần → ôm → buông, máy động, tay cầm cốc), máy đi sâu kèm qua vai, đầu xoay ba phần tư. Điểm nào không đạt thì dừng và bàn.
3. **Cổng 2, đoạn thử 20–30 giây**: chuyện mới, thoại hai người, 4–5 nơi, máy đi sâu. Chấm mù, tối đa 3 vòng, rồi chủ xưởng xem. **Không đạt thì chưa xây công cụ.**

**Phần B, trong xưởng**
4. Sửa hiến pháp, khoá mã phim cũ, nền móng.
5. US1, US2, US3, US4: tay, nhóm, sổ cảnh, máy quay, diễn xuất, bộ kiểm.
6. US6 phần cần để làm phim: Board, Video theo phần, sửa một cảnh.
7. **Cổng 3, phim nghiệm thu** 75–90 giây làm trọn bằng công cụ. Chấm mù, rồi chủ xưởng xem.
8. Chép sang app, gợi ý tiếng, tài liệu, mọi bộ test, PR (gộp là quyết định của chủ xưởng).

## Khoá của một cảnh
- Khoá = code cảnh và tệp nó nhập + bộ `kit/stage/` + bối cảnh + `tools/blender/sets/stage.py` + bản Blender, số mẫu + độ dài cảnh + giờ chữ của lời nói trong cảnh (miệng).
- Khai báo trong `plates.ts` **giống hệt nhau** ở bản nháp và bản đủ khung: đủ danh sách khung, cỡ chuẩn, tên ảnh theo khoá. Nháp hay đủ khung, và mã từng ảnh, nằm ở `public/plates/index.json`. Phép kiểm chỉ đòi những khung sắp vẽ.
- Mọi lượt vẽ tính lại khoá trước. Khoá cũ thì dừng và nêu lệnh, không dùng hình cũ.
- `kit_files` quét cả thư mục con: `kit/stage/` chỉ được tính cho phim dùng nó, như `plate.tsx`. Phim cũ giữ nguyên mã.

## Test
| Yêu cầu | Test |
|---|---|
| FR-002, FR-003 | Tay ở chỗ cầm lệch ≤ 1 % chiều cao người, 200 dáng ngẫu nhiên; với quá tay thì lỗi; nhóm ôm: không cạnh thẳng ở mép tấm |
| FR-004, FR-005, SC-004 | 18 lỗi, mỗi lỗi một cảnh nhỏ sai và một cảnh đúng |
| FR-006 | Điểm mốc trong bối cảnh và trên nhân vật cùng máy quay: lệch ≤ 2 px |
| FR-011, FR-012 | Bản nháp → đủ khung không mất duyệt Board; đổi một cảnh chỉ dựng cảnh đó; `framemd5` cảnh khác giữ nguyên |
| FR-014, SC-007 | Mã theo dõi của phim cũ và phim có nền 085 không đổi |
| FR-015 | Không có GPU thì mã 3, ở trong việc của app thì mã 3 |

## Rủi ro
- **Chất lượng là thứ chưa chắc nhất.** Máy bắt được lỗi sai, không làm ra được cái duyên. Cổng 1, cổng 2 và giới hạn 3 vòng để biết sớm, trước khi xây công cụ, không làm mãi.
- **Tấm phẳng lộ khi máy đi vòng**: đo góc lệch tối đa ở cổng 1; quá giới hạn thì đổi hướng nhìn của nhân vật hoặc cắt cảnh.
- **Giờ dựng**: bản thử 0,7–2 giây mỗi khung khi chạy một mình. Phim 8 phút là 14 400 khung, tức 2,8–8 giờ. Vượt SC-006 thì giảm số mẫu ở cảnh không có mờ nét, hoặc dựng sẵn nền cho cảnh máy đứng yên.
- **Dung lượng**: tệp tạm mới là phần nặng: bản thử dùng 687 MB cho 84 khung, tức khoảng 19 GB cho 80 giây, trong khi ổ E chỉ còn vài GB. Xoá lớp và PNG ngay sau mỗi cảnh, chỉ giữ JPG trong thư mục phim (khoảng 6 GB cho 8 phút). In dung lượng trước khi dựng, thiếu thì dừng.
- **App dùng chung code thư mục chính**: mọi code viết ở worktree `claude-Utube-086`.

## Complexity Tracking
Không thêm bộ máy hay thư viện. Bốn tệp Python mới tách theo việc (lệnh, kiểm từng khung, sổ cảnh, đo mẫu) vì mỗi cái có bộ test riêng. `angles.py` của phim AE có luật 180° và nhảy hình: dùng lại phần hình học trong `blocking.py`, không viết lại.
