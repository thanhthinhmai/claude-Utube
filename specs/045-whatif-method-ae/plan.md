# Implementation Plan: Phương pháp What If cho phim After Effects và Blender

**Branch**: `045-whatif-method-ae` | **Date**: 2026-12-01 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/045-whatif-method-ae/spec.md`

## Summary

Phim AE (gồm cả shot Blender) đi theo phương pháp What If. Thứ tự mới là: đo → luật → nhân vật một bản code → **Board** (ảnh tĩnh, tự soi 11 mục) → chuyển động sau cùng → âm thanh → master. Phần làm thêm gồm năm việc:
1. **Board** (US1): một điểm duyệt mới giữa Camera và Voice. Ảnh khung chính được dựng bằng chính bộ máy dùng cho ảnh Camera (`camstills`: một bản nháp AE và một still Blender). Có bản chấm `board/checks.json` cho 11 mục cộng sổ bẫy. Ghi chú ghim trên ảnh dùng chung `pins` như Cast và Animatic. Voice và Animatic chặn khi Board bật mà chưa duyệt.
2. **Máy quay kiểu Remotion** (US2): khối `camera` của shot có thêm kiểu `run-in`, `follow`, `pull` và hai lớp chồng là `float` (trôi tay cầm, tổng sin tất định) và `hits` (rung tắt dần hoặc chớp, neo vào mốc tiếng). Bộ dựng là `lib.jsx` (`CU.planCam`), lớp chồng đặt trên null CAM. Shot Blender giữ máy đứng yên, còn plate được dựng dư mép theo đường máy 2D cộng biên độ trôi. `learn camera` đo thêm tốc độ lúc bắt đầu, máy theo và độ trôi còn lại.
3. **Thế giới Blender và kit chuyển động AE** (US3): `blender check` đếm đồ vật, bóng tiếp xúc, nguồn sáng và tiền cảnh. Có plate động với máy đứng yên (bụi trong vệt sáng, đèn chập chờn). `kit/motion.jsx` có đổi mặt qua chớp mắt, lấy đà, giữ, quá đà và lắng, rung tắt dần, cùng đám đông tự thở và liếc.
4. **Cổng chuyển động** (US4): `tools/filmcheck/motionmeter.py` đo đúng cách đo của người dùng (xám 320×180, 30 khung/giây, trung bình |Δ độ sáng|). Cổng đo trên bản nháp Animatic và chặn việc gửi duyệt. Ở qc tầng 4, cổng chặn phim AE; với phim trang web và Remotion thì chỉ để tham khảo. `learn motion` lưu bốn số của video mẫu.
5. **Âm thanh** (US5): tiếng neo vào từ đặt 4–6 khung sau khi từ kết thúc. `sound check` báo những từ mà giọng hơn tiếng và nhạc dưới 3 dB. Có thêm `tools/ae/TRAPS.md`.

## Technical Context

**Language/Version**: Python 3 (hệ thống, không numpy) cho filmcheck, studio và runner. Python của `tools/.venv` (có numpy) dùng cho phần đo khung, giống `motioncheck.py`. ExtendScript (ES3) cho `tools/ae/kit`. Blender Python (bpy) cho `tools/blender/kit`. JavaScript thuần cho `tools/studio/studio/web/app.js`.

**Primary Dependencies**: ffmpeg, numpy (chỉ trong `tools/.venv`, đã có từ specs/023), After Effects và Blender của người dùng. Không thêm phụ thuộc mới.

**Storage**: tệp JSON trong `films/<tên>/`:
- `board/` gồm `S#.jpg`, `checks.json`, `history.jsonl`, `notes.json`
- `animatic/motion.json`
- `qc/` dùng cho tầng 4 có sẵn
- `my-styles/<style>/motion.json` lưu số của video mẫu

**Testing**: `sh tests/run.sh`, `tests/filmcheck/run.sh`, `tests/ae/run.sh`, `tests/ui/run.sh`, `tests/learn/run.sh` (unittest theo cách sẵn có, đồ giả cho AE và Blender). Riêng phép đo có bài thử kiểm số trên video thử tạo bằng ffmpeg. Nếu `films/whatif-draw-real` có trên máy thì có thêm bài so với bảng của người dùng (SC-002, bỏ qua khi không có phim).

**Target Platform**: WSL2 Linux có AE trên Windows (cầu `AfterFX -r`) và macOS. Render chỉ dùng GPU.

**Project Type**: công cụ dòng lệnh (`bin/studio`) cộng app web và desktop có sẵn.

**Performance Goals**: một ảnh Board mất ≤ 15 s mỗi shot (SC-004). Dựng lại một shot thì không dựng lại shot khác. Đo chuyển động một phim 10 phút mất ≤ 60 s (ffmpeg xuống 320×180 xám, numpy).

**Constraints**:
- Tất định: lớp trôi dùng sin với pha lấy từ hạt giống theo shot, không dùng `random` hay `wiggle` không hạt giống (SC-005).
- Phim cũ dựng ra kết quả trùng khung (SC-008): mọi phần mới tắt khi `film.json`/khối camera không ghi.
- Không AI tạo hình. Không đưa âm thanh có Sonniss vào mô hình.
- Không sửa `lib/`.

**Scale/Scope**: phim 20–80 shot. Thêm khoảng 6 mô-đun Python và 1 tệp jsx, sửa khoảng 15 tệp sẵn có.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Nguyên tắc | Kết quả |
|---|---|
| I. Spec là nguồn sự thật | ✅ Spec đã duyệt qua clarify (3 câu). Plan bám FR-001…028. |
| II. Không đoán | ✅ Các điểm còn mở (Board chạy trong việc app thế nào, nguồn ngưỡng) đã quyết ở research R9 và R4, theo luật người dùng đã nói. |
| III. MVP theo user story | ✅ US1 (Board) và US4 (cổng) độc lập, mỗi phần giao được riêng. US2, US3, US5 cộng thêm. |
| IV. Đo được | ✅ Phép đo tái tạo đúng bảng người dùng (SC-002). Mọi ngưỡng là số. |
| V. Đơn giản | ✅ Dùng lại camstills, pins, points, tiers, soundplan. Không thêm bộ máy hay dịch vụ. |
| VI. Thư viện gốc | ✅ Không chạm `lib/`. |
| VII. Ba bộ máy, AE+Blender theo shot, không AI hình | ✅ Không thêm bộ máy. Máy Blender đứng yên, máy 2D ở AE (quyết định 2026-11-27). Ảnh Board do code vẽ. |
| VIII. Học bằng đo | ✅ Kiểu máy mới phải có bằng chứng từ mẫu. Ngoại lệ là `float` và `run-in` mặc định với biên độ nhỏ, ghi nguồn "luật người dùng" như spec Clarifications. Ngưỡng > 4 là luật người dùng và được ghi rõ là đè lên số đo mẫu. |
| IX. Spec-kit cho phần mềm | ✅ Đây là sửa xưởng. Phim thử không cần spec. |
| Bản quyền | ✅ Chỉ học cách làm của kit What If, không chép dáng vẻ hay mã của `tools/remotion/wi` (LICENSE-wi). Biểu thức AE và bpy viết mới. |

Không có vi phạm. Complexity Tracking để trống.

**Re-check sau Phase 1**: thiết kế không thêm bộ máy, phụ thuộc hay lưu trữ ngoài tệp phim. Vẫn đạt.

## Project Structure

### Documentation (this feature)

```text
specs/045-whatif-method-ae/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/
│   ├── cli.md          # board, qc motion, learn motion, camera kiểu mới, blender check, sound check
│   ├── camera-block.md # trường mới của khối camera và lớp chồng
│   └── api.md          # endpoint và panel app: Board, cột chuyển động, thẻ bốn số
└── tasks.md            # /speckit-tasks
```

### Source Code (repository root)

```text
tools/filmcheck/
├── motionmeter.py      # MỚI: bốn số (chạy bằng tools/.venv), ngưỡng, phân shot, gợi ý theo nguyên nhân
├── board.py            # MỚI: dựng ảnh Board (gọi camstills), bản chấm, lịch sử, trạng thái, notes (pins)
├── boardcheck.py       # MỚI: luật 11 mục: mục đo được bằng máy + mục Claude chấm bằng mắt; mức chặn/nhắc
├── boardcli.py         # MỚI: sh bin/studio board …
├── animatic.py         # sửa: đo chuyển động bản nháp, chặn gửi duyệt khi trượt (miễn của người dùng)
├── qc.py, tiers.py     # sửa: luật motion ở tầng 4 (chặn AE, tham khảo page/remotion)
├── points.py, steps.py # sửa: điểm "board" (AE bật mặc định cho phim mới), thứ tự, chặn voice/animatic
├── camsuggest.py       # sửa: đề xuất run-in/follow/pull có bằng chứng; float+run-in mặc định "luật người dùng"
├── camcheck.py         # sửa: so kiểu mới và lớp trôi
├── soundplan.py        # sửa: neo từ +4–6 khung, báo khi không có khoảng lặng
└── soundmix.py         # sửa: báo từ có giọng hơn nền < 3 dB
tools/ae/
├── kit/lib.jsx         # sửa: CU.planCam đọc kiểu mới, CU.camFloat, CU.camHits, camInside tính float
├── kit/motion.jsx      # MỚI: CU.faceSwap, CU.anticip, CU.settle, CU.shakeDecay, CU.crowd
├── draft.py, cli.py    # sửa: ae board (một bản nháp CU.BOARD khung chính)
└── TRAPS.md            # MỚI: sổ bẫy AE/Blender (≥ 10 mục)
tools/blender/
├── kit/worldcheck.py   # MỚI: đếm đồ vật, bóng tiếp xúc, nguồn sáng, tiền cảnh (chạy trong bpy, xuất JSON)
├── kit/fx.py           # sửa: dust_beam, flicker, window_weather (plate động, máy đứng yên)
├── kit/camblock.py     # sửa: overscan theo đường 2D + float
└── cli.py              # sửa: blender check, plate --overscan tự tính
tools/style-learn/
├── sl/camlib.py        # sửa: start_speed, follow, residual drift
└── learn.py            # sửa: learn motion <bộ> → motion.json của phong cách
tools/studio/studio/
├── filmsteps.py        # sửa: board_block, motion trong animatic_block, thẻ bốn số
├── reviews.py, server.py, gate.py  # sửa: loại duyệt "board", endpoint notes/board
└── web/app.js          # sửa: panel Board, cột chuyển động, thẻ bốn số
tools/runner/agent.py, JOB.md       # sửa: bước Board trong việc phim AE
.claude/skills/film-make/SKILL.md   # sửa: thứ tự mới, đọc TRAPS trước Board và trước chuyển động
bin/studio              # sửa: định tuyến "board", "qc motion", "learn motion", "blender check", "sound check"
tests/filmcheck/test_motionmeter.py, test_board.py, test_soundrules.py
tests/ae/test_camlayers.py, test_motionkit.py
tests/ui/test_board_api.py
tests/learn/test_camlib_runin.py
```

**Structure Decision**: không có thư mục mới ở gốc. Mỗi phần nằm cạnh phần cùng loại của 034, 035, 037, 039, nên mẫu mã, test và app dùng lại được nguyên.

## Complexity Tracking

Không có vi phạm hiến pháp.
