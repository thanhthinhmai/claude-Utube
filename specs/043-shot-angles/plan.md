# Implementation Plan: Chọn góc máy theo ngữ pháp cắt của video mẫu

**Branch**: `043-shot-angles` | **Date**: 2026-11-30 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/043-shot-angles/spec.md`

## Summary

Phim AE có thêm một tệp **sơ đồ bối cảnh** `blocking.json` (toạ độ trên sàn của bối cảnh 3D: hướng máy = vị trí máy + điểm nhìn + ống kính; nhân vật = chỗ đứng + hướng mặt theo cảnh và shot; shot = cảnh + hướng máy + ai trong khung). Từ đó:

- `angles map` vẽ sơ đồ nhìn từ trên (PNG) có đường 180° và hướng máy đánh số (US1).
- `qc angles` kiểm từng chỗ cắt: vượt 180°, cắt giật < 30°, hướng nhìn/hướng đi đảo bên (chặn `ae render`, tier `angles`, miễn theo shot chỉ người dùng), và lệch ngữ pháp cắt của phong cách (chỉ báo) (US2).
- `learn grammar` đo ngữ pháp cắt từ nhãn hai lượt của bộ mẫu vào `my-styles/<style>/grammar.json` (FR-007).
- `angles suggest` tìm chuỗi (cỡ cảnh, hướng máy) cho từng cảnh bằng quy hoạch động (Viterbi) trên các hướng máy có sẵn và các hướng **sinh ra từ chỗ đứng** (hai người, qua vai, một người, ngược), với luật chặn là ràng buộc cứng và ngữ pháp video mẫu là chi phí; mỗi phương án có cặp shot mẫu làm bằng chứng; ghi `angles/options.json`; `angles choose` ghi vào `shot_plan.<S>.angle`, rồi `camera suggest` (039) chạy trên cỡ đã chọn (US3).
- `angles board` ghép storyboard mỗi cảnh (sơ đồ + ảnh thử theo thứ tự + dấu lỗi), và trang Camera của app thêm chế độ xem chuỗi (US4).

Thứ tự làm: lỗi dữ liệu 039 đã sửa (c1944c1) → US1 → US2 → grammar → US3 → demo → US4.

## Technical Context

**Language/Version**: Python 3.12 (venv `tools/.venv` của xưởng, như `camstills.py`/`depthcheck.py`); JavaScript thuần cho trang Camera (`tools/studio/static/app.js`).
**Primary Dependencies**: thư viện chuẩn + Pillow (đã có trong venv, dùng để vẽ sơ đồ và storyboard). Không thêm gói mới.
**Storage**: tệp JSON trong thư mục phim (`blocking.json`, `angles/options.json`, `checks.json → tiers.angles`) và trong phong cách (`my-styles/<style>/grammar.json`).
**Testing**: `unittest` trong `tests/filmcheck/` (phim tổng hợp, không cần AE/Blender), `tests/learn/` cho `learn grammar`; `tests/ui/` cho trang Camera.
**Target Platform**: WSL2/Linux và macOS (lõi), app desktop.
**Project Type**: công cụ dòng lệnh của xưởng + trang web cục bộ.
**Performance Goals**: `qc angles` ≤ 10 s cho 60 shot (SC-006); `angles suggest` ≤ 10 s cho 60 shot.
**Constraints**: không dùng mô hình AI tạo hình (VII); số liệu ngữ pháp chỉ lấy bằng đo (VIII); miễn chỉ người dùng (FR-008).
**Scale/Scope**: phim 8–200 shot, 1–10 bối cảnh, ≤ 6 nhân vật mỗi cảnh.

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | Đạt: spec đã làm rõ (2 câu), plan theo spec. |
| II. Không đoán | Đạt: hai quyết định đã hỏi; các mặc định ghi ở Assumptions của spec và research R1–R8. |
| III. MVP theo story | Đạt: US1 (sơ đồ) tự chạy và tự test; US2 dùng US1; US3 dùng US1+US2; US4 P2. |
| IV. Đo được | Đạt: SC-001…SC-007 đo bằng số; phim tổng hợp có lỗi cài sẵn; video demo xem thật. |
| V. Đơn giản | Đạt: một tệp dữ liệu mới, ba mô-đun Python, không thêm gói. Viterbi giải thích ở Complexity Tracking. |
| VI. Thư viện gốc | Đạt: không chạm `lib/`. |
| VII. Ba bộ máy | Đạt: không thêm bộ máy; ảnh nền mới vẽ bằng Blender của xưởng (FR-011 + clarify). |
| VIII. Học bằng đo | Đạt: `grammar.json` đo từ nhãn hai lượt đã thống nhất, có mã shot mẫu làm bằng chứng; kiểm lại với `camera-042.md` (SC-005). |
| IX. Spec-kit cho phần mềm | Đạt: video demo làm theo skill film-make, không có spec riêng. |

Sau Phase 1: không đổi.

## Project Structure

### Documentation (this feature)

```text
specs/043-shot-angles/
├── plan.md · research.md · data-model.md · quickstart.md
├── contracts/cli.md          # lệnh angles …, learn grammar, qc angles, cổng render
├── contracts/blocking.md     # định dạng blocking.json và cách chiếu
└── tasks.md                  # /speckit-tasks
```

### Source Code (repository root)

```text
tools/filmcheck/
├── blocking.py      # MỚI: đọc/kiểm blocking.json, chiếu phối cảnh (tổng quát hoá films/move-demo/plan/proj.py),
│                    #      đường hành động, phía, góc giữa hai hướng máy, cỡ cảnh ước từ chiều cao người trên ảnh
├── angles.py        # MỚI: qc angles (luật liền mạch + ngữ pháp), gate(), suggest (Viterbi), choose
├── anglemap.py      # MỚI: vẽ sơ đồ nhìn từ trên và storyboard mỗi cảnh (Pillow)
├── anglecli.py      # MỚI: lệnh `angles map|suggest|choose|show|board`
├── cli.py           # thêm qc-angles, chuyển `angles …`
├── tiers.py         # ANGLE_RULES, miễn chỉ ngoài việc của app
└── camsuggest.py    # đọc shot_plan.<S>.angle.size khi có (cỡ đã chọn)
tools/ae/
├── film.py          # kiểm shot_plan.<S>.angle
└── cli.py           # ae render: thêm angles.gate() cạnh depthcheck.gate()
tools/style-learn/
├── sl/grammar.py    # MỚI: learn grammar <bộ> [--write <style>]
└── learn.py         # lệnh grammar
tools/studio/static/app.js + studio/filmsteps.py   # US4: chế độ Storyboard ở trang Camera
bin/studio            # chuyển `angles …`, `qc angles`
tests/filmcheck/test_blocking.py · test_angles.py · test_anglemap.py
tests/learn/test_grammar.py · tests/ui/ (storyboard)
.claude/skills/film-make/SKILL.md · tools/CLAUDE.md · CLAUDE.md   # tài liệu luồng
```

**Structure Decision**: đặt cạnh các bước kiểm của 038/039 trong `tools/filmcheck/`, cùng khuôn tier + gate + miễn của `depthcheck.py`.

## Complexity Tracking

| Phần | Vì sao cần | Cách đơn giản hơn bị loại vì |
|---|---|---|
| Viterbi trên (hướng máy × cỡ cảnh) cho mỗi cảnh | Luật 180°/30°/hướng nhìn là ràng buộc **giữa hai shot liền nhau**, ngữ pháp là phân bố bước đổi cỡ: tối ưu từng shot riêng (như `camera suggest`) không bảo đảm chuỗi qua luật. | Tham lam từng shot: hay kẹt (shot sau không còn hướng hợp lệ), lệch phân bố bước đổi cỡ. Số trạng thái nhỏ (≤ ~12 hướng × 6 cỡ), nên Viterbi là O(n·k²), vài ms. |
| Sinh hướng máy từ chỗ đứng | Bối cảnh thường chỉ có 2–4 ảnh nền; hội thoại cần qua vai và một người ở cùng phía đường. | Chỉ chọn trong ảnh nền đã có: không có qua vai, lặp hướng, dễ cắt giật (đúng lỗi người dùng thấy). |
