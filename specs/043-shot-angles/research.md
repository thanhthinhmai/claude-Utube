# Research: Chọn góc máy theo ngữ pháp cắt của video mẫu

## R1. Nguồn toạ độ: sơ đồ bối cảnh viết tay, chiếu bằng camera của ảnh nền
- **Decision**: Mỗi phim AE có `blocking.json` trong toạ độ mét của bối cảnh Blender (z lên trên, sàn z = 0). Hướng máy = `frm`, `look`, `lens` (mm, phim 36 mm), giống bảng plate của `films/move-demo/plan/ls_plates.py`. Chỗ đứng nhân vật trên sàn; chiếu ra điểm ảnh và tỉ lệ rig bằng cùng phép chiếu của `proj.py` (đưa vào `tools/filmcheck/blocking.py`), để jsx đặt nhân vật đúng chỗ.
- **Rationale**: Bối cảnh Blender đã có toạ độ; phép chiếu đã được dùng thật ở move-demo/lie-sense. Một nguồn cho cả kiểm, gợi ý và đặt nhân vật.
- **Alternatives**: suy chỗ đứng từ jsx (toạ độ điểm ảnh của từng shot) → không có sàn chung, không tính được đường 180°; đo từ ảnh bằng mô hình → chậm, sai, không cần.

## R2. Đường hành động và phía
- **Decision**: Cặp chính của shot = hai người trong khung có `talk_to` nhau (hoặc hai người đầu tiên trong `frame`); đường = đoạn thẳng qua chỗ đứng của họ, kéo dài vô hạn. Phía của hướng máy = dấu của tích có hướng 2D `cross(B−A, cam−A)`; |khoảng cách tới đường| < 0,25 m thì "trên đường". Một người: đường theo hướng mặt (hoặc hướng đi). Đường của một cảnh giữ từ shot có cặp chính cho tới shot có `line_reset` (nhân vật hay máy đi qua đường trong shot).
- **Rationale**: Đúng định nghĩa luật 180° (StudioBinder, MasterClass); kiểm được bằng số.

## R3. Luật 30° và "cùng chủ thể"
- **Decision**: Góc giữa hai hướng máy = góc giữa hai vectơ `look − frm` chiếu xuống sàn. Cắt giật khi: cùng cảnh, cùng tập người trong khung, cùng cỡ cảnh, góc < 30° và vị trí máy cách nhau < 1 m. Cùng ảnh nền khác cỡ ≥ 1 bậc thì không phải cắt giật (edge case).
- **Rationale**: Luật 30° chuẩn; video mẫu đổi góc ở mọi chỗ cắt cùng cỡ cùng nơi (camera-042 §3).

## R4. Hướng nhìn và hướng đi trên màn hình
- **Decision**: Với mỗi người có mặt ở cả hai shot liền nhau trong cùng cảnh, bên màn hình của hướng mặt = dấu của `dot(face, cam.right)`; khác dấu → `eyeline_flip`. Người đi (`path`) dùng vectơ đi tương tự → `travel_flip`. Bỏ qua khi |dot| < 0,2 (nhìn thẳng vào hoặc ra máy).
- **Rationale**: Đổi bên hướng nhìn là triệu chứng trực tiếp của vượt đường; kiểm riêng để bắt cả cảnh một người.

## R5. Cỡ cảnh của một shot
- **Decision**: Cỡ cảnh ước từ chiều cao người chính trên khung sau zoom bắt đầu: tỉ lệ chiều cao người / chiều cao khung, ngưỡng lấy từ `camera.json → by_size.subject_h` của phong cách (trung điểm giữa các trung vị kề nhau). Thiếu thì dùng ngưỡng mặc định của xưởng (ecu > 2,2 · cu 1,3–2,2 · med 0,75–1,3 · wide 0,3–0,75 · huge < 0,3, theo chiều cao người đầy đủ). `insert` = không có người trong khung.
- **Rationale**: Đo được từ phép chiếu, không cần dựng. Ngưỡng theo video mẫu.

## R6. Ngữ pháp cắt của phong cách (`learn grammar`)
- **Decision**: Đọc `references/<bộ>/profile/v*/shots.json` (nhãn hai lượt đã thống nhất: `labels.agree`, bỏ `short`), tính: phân bố bước đổi cỡ (0/1/2/≥3 bậc trên thang ecu–huge, insert riêng), tỉ lệ vào/ra, chuỗi cùng cỡ p95 và max, tỉ lệ góc (eye/ots/high/top/low), tỉ lệ khung (single/two/group/crowd/none) theo kiểu cảnh, shot cuối (độ dài so với trung vị, tỉ lệ kéo ra), và **cặp chuyển** (cỡ, góc, khung) → (cỡ, góc, khung) kèm ≤ 5 cặp shot mẫu làm bằng chứng. Ghi `my-styles/<style>/grammar.json`.
- **Rationale**: VIII (đo, không chép tay). Kiểm lại với camera-042 (SC-005).

## R7. Gợi ý theo chuỗi: Viterbi
- **Decision**: Mỗi cảnh: ứng viên hướng máy = các hướng đã có của bối cảnh + hướng sinh từ chỗ đứng (R8); ứng viên cỡ = các cỡ đạt được trên hướng đó với zoom bắt đầu 1,0–2,0. Chi phí chuyển = ∞ nếu vi phạm luật chặn (R2–R4); còn lại = −log P(bước đổi cỡ) − log P(cặp chuyển (cỡ, góc, khung)) theo grammar + phạt chuỗi cùng cỡ > p95 + phạt hướng "cần ảnh nền mới" (nhỏ ở giai đoạn thử, lớn ở phim thật khi không vẽ được) + thưởng dùng đúng gợi ý trong `shot_plan` (người dùng chọn = cố định). Phương án 1 = đường tốt nhất; phương án 2–3 cho mỗi shot = trạng thái tốt nhì/ba ở shot đó với phần còn lại tối ưu lại, chỉ giữ cái khác cỡ hoặc khác hướng ≥ 30°.
- **Rationale**: Ràng buộc giữa cặp shot liền nhau; trạng thái nhỏ.
- **Alternatives**: tham lam; tìm kiếm ngẫu nhiên. Loại (Complexity Tracking).

## R8. Hướng máy sinh từ chỗ đứng
- **Decision**: Với cặp chính A, B (khoảng cách d, trung điểm M, pháp tuyến n về phía đã chọn của đường):
  - `two`: máy ở M + n·max(2,2·d), cao 1,25 m (ngang mắt kid 1,3 m), nhìn M, 24–28 mm.
  - `ots_A` (qua vai A nhìn B): máy sau A lùi 0,9 m theo hướng B→A, lệch 0,35 m về phía n, cao 1,2 m, nhìn B, 35 mm; A vào khung tiền cảnh (dirty).
  - `single_A`: máy cùng phía n, lệch 35° so với trục A–B, cách A 1,8 m, nhìn A, 35 mm. Tương tự cho B.
  - `wide`: máy lùi 2× khoảng `two`, 22–24 mm; `high` chỉ cho cỡ huge (camera-042: góc cao gần như chỉ ở huge).
  - Một người: `front3q` (35° lệch hướng mặt), `side`, `back` (sau lưng, cùng phía).
  Mỗi hướng sinh ra kiểm vật cản thô (hộp bao của bối cảnh nếu kit có) rồi so với hướng đã có (vị trí < 0,5 m, góc < 10° → dùng ảnh nền đã có).
- **Rationale**: Video mẫu dùng qua vai/đầu mờ trong hội thoại, đổi góc mọi lần cắt cùng cỡ (camera-042 §2–3).

## R9. Cổng render và miễn
- **Decision**: tier `angles` trong `checks.json`; `angles.gate()` gọi trong `tools/ae/cli.py` cạnh `depthcheck.gate()`; luật chặn `cut_180|cut_jump|eyeline_flip|travel_flip`; luật báo `grammar_step|grammar_run|grammar_angle|grammar_end`; `ANGLE_RULES` trong `tiers.py`, `add_exception` từ chối trong việc của app (như DEPTH_RULES). Phim không có `blocking.json` thì gate không chặn (phim cũ), `qc angles` chỉ chạy ngữ pháp.
- **Rationale**: Clarify Q1; cùng khuôn 038.

## R10. Storyboard
- **Decision**: `angles board <phim>` vẽ mỗi cảnh một ảnh JPG 1920 rộng: sơ đồ bên trái (đường 180°, nửa sàn tô, hướng máy đánh số), dải ảnh thử bên phải (ảnh `camera/stills/S#-o#.jpg` của phương án đang chọn, nếu thiếu thì khung xám ghi cỡ/hướng), chữ cỡ và góc dưới ảnh, dấu đỏ tại chỗ cắt có lỗi. App: trang Camera thêm nút "Storyboard" hiển thị cùng dữ liệu từ `GET /jobs/{id}/angles` (JSON) và ảnh sơ đồ.
- **Rationale**: Một ảnh mỗi cảnh dùng được cả trong chat lẫn app.
