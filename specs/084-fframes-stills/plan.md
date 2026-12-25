# Implementation Plan: fframes vẽ mọi hình của phim Remotion

**Branch**: `084-fframes-stills` | **Spec**: [spec.md](spec.md) | **Research**: [research.md](research.md)

## Tóm tắt
Mọi ảnh đã đi qua `engine.run`. Ta dạy đường fframes nhận thêm việc "ảnh" và các composition khác, rồi cho các bước hỏi bộ vẽ **theo phim** thay vì luôn lấy Chrome.

## Constitution Check
- **VII cần sửa (4.4.0)**: câu "Ảnh tĩnh, Board, Design và tiếng do code phim phát vẫn qua Remotion" thành "Mọi hình của phim fframes vẽ bằng fframes; chỉ tiếng do code phim phát vẫn qua Remotion". **Chủ xưởng duyệt cùng plan này.**
- Ba bộ máy giữ nguyên. fframes vẫn ghim 1.5.0, không sửa. Không thêm thư viện. Không đụng `lib/`.
- Chỉ dựng bằng GPU: giữ, mã 3 khi không có GPU.

## Thay đổi
| Phần | Tệp | Việc |
|---|---|---|
| Xuất lô ảnh | `tools/fframes/src/main.rs` | Clip có bộ mã hoá `png` (rgb24), dùng lại đường `still` sẵn có |
| Khung rời, composition khác | `tools/remotion/svg/entry.tsx` | Nhận danh sách khung, chọn Main, Board, Design, Cam, CamEdge; thêm việc in CamData |
| Đường fframes | `tools/remotion/ffpath.py` | `stills()`: đánh số lại khung, vẽ một lần, cắt ra PNG hoặc JPG; nhận `comp` |
| Chia việc | `tools/remotion/engine.py` | `_run_ff` gửi mọi ảnh và video sang fframes, chỉ giữ tiếng tự phát ở Remotion |
| Nơi gọi | `tools/remotion/cli.py`, `tools/filmcheck/design.py` | Hỏi `engine.browser(doc)`, trừ `ffcompare` và phép dò `--cpu` |
| Bảng máy 3D | `tools/remotion/svg/tosvg.mjs` | Bộ đổi hiểu ô đặt theo pixel và dòng chữ. Không sửa `kit/cam/board.tsx`: sửa kit làm cũ mọi duyệt của phim 3D (FR-008) |
| Chờ khoá | `tools/fframes/ff.py`, `ffpath.py` | Chờ và nêu phim đang giữ, tối đa 10 phút |
| Tài liệu | hiến pháp, `CLAUDE.md`, `tools/fframes/CLAUDE.md`, `docs/guide/06`, skill `film-make` | Theo FR-010 |

## Thứ tự
1. Xuất lô PNG, build riêng, đo lại R1. **Cổng**: dưới 5 lần, hoặc hình không đạt SC-002, thì dừng và báo.
2. Design, Animatic, Actions, Board (US1).
3. Camera (US2).
4. Chờ khoá (US3).
5. Tài liệu, mọi bộ test, một phim thật chạy khi chặn Chrome.

## Rủi ro
- **Việc `vay-gio` đang chạy**: làm trong worktree riêng, thư mục Windows riêng. Chỉ đưa vào `main` và build chương trình mới khi không có lượt vẽ nào.
- **App desktop**: cần một bản cài mới. Phát hành là quyết định riêng của chủ xưởng.
- **Hình lệch nhẹ so với Remotion** (phông, hạt nhiễu): lợi thêm là ảnh duyệt trùng bộ vẽ với video cuối.
