# Research: 045 Phương pháp What If cho phim AE và Blender

## R1. Phép đo chuyển động
- **Decision**: đặt trong `tools/filmcheck/motionmeter.py`. ffmpeg chạy `-vf scale=320:180,format=gray -r 30 -f rawvideo`, rồi numpy lấy `d[i] = mean|f[i+1]−f[i]|`, nối thêm `d[-1]` để độ dài bằng số khung. Bốn số:
  - `mean = d.mean()`
  - `still_pct = (d < 0.3).mean()`
  - `shot_median = median(mean(d[a+1:b-1]) cho mỗi shot)`, bỏ khung cắt ở hai đầu
  - `weak = số shot có mean < 1.5`, kèm tỉ lệ trên tổng shot

  Shot lấy từ `timing.json` (khung bắt đầu và kết thúc) của phim AE, từ `timeline.json` của Remotion, và từ điểm cắt của qc ở phim trang web. Mô-đun chạy bằng `tools/.venv/bin/python` như `motioncheck.py`. Thiếu venv thì thoát mã 3, không bao giờ cho qua im lặng.
- **Rationale**: đây đúng là `fd2.py` đã tái tạo bảng của người dùng. draw-real ra 4.41 / 1.9 % / 3.17 / 2 trên 44, khớp từng số. Python hệ thống không có numpy.
- **Alternatives**: craft.py (đo kiểu máy, không ra cùng số) bị loại. Python thuần chậm khoảng 100 lần, bị loại.

## R2. Nguồn ngưỡng
- **Decision**: ngưỡng là hằng số trong `motionmeter.THRESHOLDS = {mean_gt: 4.0, still_max: 0.02, shot_median_min: 3.0, weak_max: 0.05, still_px: 0.3, weak_px: 1.5}`, ghi nguồn "luật người dùng 2026-12-01". `learn motion` lưu số của mẫu vào `my-styles/<s>/motion.json` để hiện bên cạnh, không đổi ngưỡng.
- **Rationale**: FR-021 nói ngưỡng không suy ra từ mẫu. Mẫu bright-suburb chỉ khoảng 2.05.

## R3. Đo sớm trên bản nháp Animatic
- **Decision**: bản nháp `animatic/draft.mp4` là ¼ cỡ, nhưng phép đo thu về 320×180 nên ra cùng số (sai lệch do nén đo trên phim thử ≤ 0.1). Kết quả ghi vào `animatic/motion.json` cùng `draft_sha`. `animatic` từ chối gửi duyệt (review kind `animatic`) khi một ngưỡng trượt và không có miễn `motion` của người dùng trong `qc/exceptions` (dùng `tiers.add_exception` có sẵn, thêm luật `motion`, shot `*`).
- **Rationale**: chặn trước khi tốn render đủ cỡ. Tầng 4 đo lại trên master.
- **Alternatives**: chỉ đo ở tầng 4 thì phát hiện muộn, bị loại.

## R4. Gợi ý theo nguyên nhân
- **Decision**: với mỗi shot yếu, `motionmeter.diagnose` tách hai phần:
  - phần máy: ước từ khối camera (zoom/s, drift/s, có float hay không)
  - phần trong khung: lấy `d` của shot trừ phần máy ước
  
  Từ đó ra gợi ý: "máy đứng hoặc chậm: thêm run-in/float", "trong khung đứng yên quá N khung: thêm sống nhỏ (thở, chớp, crowd, bụi)", "khung lặp liền (đứng yên > 0.3 s): giữ hình quá lâu". Đây là gợi ý, không tự sửa.
- **Rationale**: ước tính đóng góp ở phiên trước là máy +1.7, trong khung +1, grain +0.25.

## R5. Lớp trôi tay cầm (float) trong AE
- **Decision**: biểu thức tất định trên vị trí và góc của null CAM (cha của mọi lớp shot, như `CU.planCam`):
  `x = A·(0.6 sin(2π·0.23t+φ1) + 0.3 sin(2π·0.51t+φ2) + 0.1 sin(2π·1.07t+φ3))`, y tương tự với tần số khác, góc ≤ 0.15°.
  - Pha φ lấy từ băm của `film+shot`.
  - A mặc định là 0.25 % chiều rộng khung. Shot có thể đặt `float.amp` hoặc `float: false`.
  - Viết thành khoá ở mỗi khung (bake bằng script), không viết biểu thức.
- **Rationale**: tổng sin là cách camF của kit What If làm. Bake bảo đảm tất định trên mọi máy và cho `camInside` tính được mép (FR-010). `wiggle()` của AE có hạt giống nhưng khó tính trước biên.
- **Alternatives**: `wiggle` có seedRandom bị loại vì không tính được biên lộ mép trong Python.

## R6. Run-in, follow, pull
- **Decision**:
  - `run-in`: đường zoom và drift có ease vào 0 % (vận tốc lúc khung đầu đã bằng tốc độ trung bình), ease ra theo `ease` của mẫu. Trong AE là keyframe `KeyframeEase(0, 0.1)` ở đầu và influence theo `camsuggest.ease_ae` ở cuối.
  - `follow`: danh sách điểm `[{t, cx, cy, scale}]` (≥ 3). Mỗi khoá trễ `lag` giây (mặc định 0.12 s) so với điểm của nhân vật, ease mềm giữa các khoá.
  - `pull`: zoom từ scale > 1 về 1, có ease ra dài để lộ cảnh.

  Cả ba kiểu là trường `move` mới của khối camera, giữ `start/end` cũ khi vắng.
- **Rationale**: kf và camT của kit Remotion: chuyển động có vận tốc ngay khung đầu làm Δ độ sáng không rơi xuống 0 ở đầu shot.

## R7. Rung và chớp neo vào tiếng
- **Decision**: `camera.hits: [{cue, kind: shake|flash, amp, decay}]`, `cue` là id cue của `sound/plan.json`. Lúc dựng, `soundplan.resolve()` cho thời điểm cue theo `timing.json`. Rung là `amp·e^(−t/decay)·sin(2π·18t)` được bake. Chớp là lớp trắng có độ mờ từ 0.6 về 0 trong 4 khung. Cue bị bỏ (dropped) thì hit bỏ theo và báo.
- **Rationale**: FR-009 yêu cầu đi theo mốc khi thời lượng đổi. soundplan đã tính lại mốc.

## R8. Blender: máy đứng yên, plate dư mép
- **Decision**: `camblock.from_block` trả thêm `overscan` = max(scale cực đại của đường 2D, 1 + 2·float.amp + biên hits) + 2 %. `blender plate` và `build` dựng plate lớn hơn khung đúng tỉ lệ đó. `CU.camInside` trong AE dùng bao của đường cộng float đã bake.
- **Rationale**: quyết định 2026-11-27 cho Blender là nền tĩnh, mọi chuyển động máy làm ở AE.

## R9. Board: dựng ảnh và chạy trong việc app
- **Decision**:
  - Ảnh Board: gọi lại `camstills` với `CU.BOARD=1`. Một bản nháp AE vẽ khung chính của mỗi shot (khung `board_at`, mặc định 40 % shot), khung máy là khung của phương án đã chọn tại thời điểm đó, nhân vật ở tư thế khoá. Shot Blender dùng `blender build S# --still <khung> --half` (960 px, Board cần 960×540). Kết quả xuất 960×540 JPG vào `board/S#.jpg`.
  - Dựng lại theo shot: chỉ các shot có tệp nguồn đổi (băm `ae/S#.jsx`, `blender/S#.py`, khối camera, cast).
  - Trong app: điểm duyệt `board` thêm vào `POINT_KINDS`. Việc phim ở runner chạy `board build` → Claude chấm (`board check --write`) → sửa → `review board`, giống Cast. Người dùng ghim ghi chú, rồi "Send notes to Claude" tạo lượt sửa.
- **Rationale**: SC-004 yêu cầu ≤ 15 s mỗi shot. camstills đã đạt khoảng 6–10 s một shot.

## R10. Chấm 11 mục: máy chấm và Claude chấm
- **Decision**: `boardcheck.py` chia hai loại.
  - Máy đo được:
    - (4) cùng cỡ và góc với shot liền kề: từ shot_plan
    - (6) chữ ít: đếm lớp chữ trong `ae/S#.jsx`
    - (7) đủ đồ vật: worldcheck cho shot Blender
    - (3) bóng tiếp xúc: worldcheck
  - Claude chấm bằng mắt: phối cảnh, vật trôi, tay hoặc mặt bị che, nhân vật nổi bật nhất, liền mạch, đọc được trong 1 s, ánh sáng có nguồn, chiều sâu, nhân vật là của mình.

  Claude ghi kết quả bằng `board check S# --item <id> --fail "…" --at x,y` hoặc `--pass`. Mức theo spec: 6 mục chặn, 5 mục nhắc, thiếu bóng tiếp xúc thì chặn. `board send` từ chối khi còn mục chặn đang lỗi hoặc còn shot chưa chấm.
- **Rationale**: không có mô hình thị giác trong xưởng. Claude Code là người soi, như Cast. Phần máy đo được thì đo.

## R11. Kit chuyển động AE
- **Decision**: thêm `tools/ae/kit/motion.jsx`, được `lib.jsx` nạp:
  - `CU.faceSwap(layerA, layerB, t, eyes)`: 2 khung nhắm mắt quanh t, đổi mặt khi mắt nhắm
  - `CU.anticip(prop, t0, t1, from, to, {back:0.12, hold:0.08, over:0.06})`
  - `CU.settle(prop, t, amp, decay)`
  - `CU.shakeDecay(prop, t, amp, decay, hz)`
  - `CU.crowd(layers, seed)`: thở 0.25 Hz ± 2 % scale, liếc mỗi 2–4 s, chớp mỗi 3–5 s, tất cả theo hạt giống

  Mọi thứ đều bake khoá, không dùng random không hạt giống.
- **Rationale**: tương ứng poseAt, faceAt, settle, Crowd của kit Remotion. Viết lại cho ES3.

## R12. Luật âm thanh
- **Decision**:
  - `soundplan.resolve`: cue neo `word` lấy `end(word) + offset`, offset mặc định 5 khung, kẹp trong 4–6. Nếu khoảng tới từ kế tiếp nhỏ hơn 4 khung hoặc đè lên giọng nói thì cue giữ ở +4 và ghi `warn: no_gap`, không dời đè.
  - `soundmix`: sau khi trộn, tính RMS giọng và RMS (tiếng + nhạc) theo khung 50 ms trong từng từ (words.json). Từ nào hơn < 3 dB thì ghi `mix_report.json` và báo trong `sound mix`.

  Mọi số đo làm bằng DSP của chính xưởng, không đưa vào mô hình nào (Sonniss).
- **Rationale**: FR-023, FR-024. soundmix đã có lufs và rms.

## R13. Phim cũ không đổi (SC-008)
- **Decision**: điểm `board` chỉ bật mặc định cho phim tạo sau ngày ra tính năng (`film.json.created` ≥ ngày phát hành, hoặc `points.json` không có). Phim cũ giữ danh sách điểm đã lưu. Khối camera không có `move` mới hay `float` thì `CU.planCam` đi đúng nhánh cũ. Riêng `float` và `run-in` mặc định chỉ được `camsuggest` ghi vào phương án mới, không áp ngầm lúc dựng. Cổng chuyển động ở tầng 4 chặn phim AE có điểm `board` bật (người dùng bật cho phim cũ bằng `points <film> on board`). Phim AE cũ chưa bật chỉ được tham khảo, đúng Edge Case của spec.
- **Rationale**: dựng lại phim cũ phải ra cùng khung. Kiểm bằng `tests/ae` so khóa sinh ra trước và sau.

## R14. Sổ bẫy
- **Decision**: `tools/ae/TRAPS.md`, mỗi mục gồm tên, cách nhận ra, cách tránh và mục 11 điểm liên quan. Nội dung lấy từ traps.md của What If (chỉ cách làm), bài học charisma-30, continuity-check và lỗi lộ mép. Có ít nhất 10 mục. `board check` đọc tiêu đề các bẫy hình để thêm vào bản chấm dưới dạng mục nhắc.
