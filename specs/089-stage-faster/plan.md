# Implementation Plan: Vẽ nhanh hơn cho phim người phẳng trong bối cảnh 3D (đợt 1)

**Branch**: `089-stage-faster` | **Date**: 2026-12-29 | **Spec**: [spec.md](spec.md)

## Summary

Vẽ lớp người gối với Blender trong cùng một nơi, 16 mẫu cho phim mới, soi bối cảnh trước khi vẽ, chờ duyệt phần đầu trước khi vẽ đủ khung phần khác, Design không đòi cảnh đã vẽ, giới hạn lượt chạy theo độ dài phim. Không đổi tệp nào nằm trong khoá hình (`stage.py`, `entry.py`, `diorama.py`, `kit/stage/`), nên phim cũ giữ nguyên ảnh và các bước đã duyệt.

## Technical Context

**Language**: Python 3.12 (công cụ, script Blender), không thêm phụ thuộc · **Blender** 5.2 EEVEE trên GPU · **fframes** (lớp người)
**Storage**: tệp JSON trong thư mục phim và thư mục làm việc của Blender
**Testing**: `tests/remotion`, `tests/blender`, `tests/online`, `tests/filmcheck`; nghiệm thu đo thật trên bản sao "Bánh cô Ba"
**Target**: Windows + WSL2, một GPU · **Scale**: phim tới 30 phút, khoảng 45.000 khung

## Constitution Check

| Nguyên tắc | Kết quả |
|---|---|
| VI. Không sửa `lib/` | Đạt |
| VII. Ba bộ máy, hình do code, dựng trên GPU | Đạt: vẫn cảnh sân khấu Blender và người do fframes vẽ; không GPU thì dừng (mã 3) |
| VIII. Kết luận có số đo | Đạt: thời gian từng phần được ghi mỗi lượt; ngưỡng soi đo từ bối cảnh thật |
| IX. Spec-kit cho phần mềm | Đạt |
| Sandbox của việc trên app (specs/087) | Đạt: việc chỉ gửi tên, số và khoá; bối cảnh vẫn qua `safeset` |

Kiểm lại sau thiết kế: không đổi. Không có vi phạm cần giải trình.

## Thiết kế

1. **Số mẫu** (`stageshots.samples(doc)`): `film.json → samples`, chỉ 16 hoặc 32; vắng = 32. `remotion new --look stage` ghi 16. `look_key` chỉ thêm số mẫu khi khác 32, nên khoá phim cũ không đổi. Yêu cầu vẽ của app mang thêm `samples`.
2. **Vẽ gối nhau** (`stageshots.draw_set(..., cards=[scene])`): một luồng vẽ lớp người theo nhóm cảnh nhỏ, xong cảnh nào đặt tệp `READY` cảnh đó. Blender chạy script mới `sets/lane.py`: gọi `stage.main()` nguyên bản nhưng chờ `READY` trước khi mở `scene.json`. Thứ tự vẽ người xen kẽ theo cảnh đầu của từng Blender. Cả hai dùng chung một khoá GPU. Thiếu bộ nhớ, hoặc chạy lại sau khi Blender chết: vẽ hết người rồi mới mở Blender.
3. **Thời gian** : `out/stage/timing.json` (chat và việc của app cùng dạng); app đọc `times.json` từ thư mục lượt vẽ.
4. **Soi bối cảnh** (`tools/remotion/setprobe.py` + `tools/blender/sets/probe.py`): mỗi nơi và giờ lấy tối đa 6 góc máy khác nhau từ các cảnh, vẽ ảnh nhỏ không có người, bắn tia để biết pixel nào là trời. Luật `set_sky`, `set_dark`, `set_burnt` chặn; `set_bare` nhắc. Lưu theo khoá ở `out/stage/probe.json`. Trong app: loại yêu cầu `probe`. Miễn bằng `qc except <phim> <bối cảnh> set_…` (chỉ chủ xưởng).
5. **Chờ phần đầu** (`stageshots.make`, chỉ khi vẽ đủ khung): phim quy trình đầy đủ, ≥ 2 phần, dài > 90 giây, còn cảnh ngoài phần đầu cần vẽ mà video phần đầu chưa duyệt thì từ chối, nêu lệnh cho phần đầu. `video send` ghi thời gian vẽ thật và ước tính phần còn lại.
6. **Design**: `plates.check` với bảng Design chỉ xét nền mà `design.tsx` và tệp dùng chung gọi tới; bảng nào gọi cảnh chưa vẽ thì `design build` bỏ riêng bảng đó và nêu tên cảnh.
7. **Giới hạn lượt chạy** (`worker.run_limit_of(job)`): 60 phút + 10 phút cho mỗi phút phim, trần 8 giờ. `STUDIO_RUN_LIMIT_S` đặt sẵn thì dùng đúng số đó. Giờ chờ Blender đã không tính từ specs/087.
8. **25 khung/giây**: phim mẫu `template-stage` chuyển sang 25; dùng phần sửa 25 fps của `studio-ff` và `stageledger` đang có trên nhánh.

## Project Structure

```text
tools/remotion/   stageshots.py · setprobe.py (mới) · plates.py · cli.py · template-stage/
tools/blender/    sets/lane.py (mới) · sets/probe.py (mới) · draws.py · drawrun.py · drawclient.py
tools/filmcheck/  design.py · partvideo.py · workflowcli.py
tools/runner/     worker.py · JOB.md / agent.py (lời dặn)
tests/            remotion/ · blender/ · online/
docs/guide/06-video-remotion.md · .claude/skills/film-make/SKILL.md · tools/remotion/CLAUDE.md
```
