# Implementation Plan: Blender trong app

**Branch**: `087-blender-in-app` | **Date**: 2026-12-28 | **Spec**: [spec.md](spec.md)

## Summary

Claude trong app xin dựng cảnh theo tên; phần lõi của app mở Blender trên GPU, báo tiến độ và trả ảnh về phim. Chỉ phần Blender ra khỏi hộp cát; tính khung, bộ kiểm và vẽ nhân vật ở lại trong việc. Một hàng chờ GPU chung cho app và chat, cho cả Blender lẫn đường vẽ nhanh.

## Technical Context

**Language/Version**: Python 3.12 (lõi, công cụ), JavaScript thuần (giao diện), Python của Blender 5.x
**Primary Dependencies**: đã có sẵn: FastAPI, Remotion 4.0.530, fframes 1.5.0. Không thêm thư viện
**Storage**: tệp JSON trong `$STUDIO_DATA/blender/draws/`; chỗ làm việc trên ổ Windows
**Testing**: unittest với Blender giả và fframes giả; một lượt thật trên GPU
**Target Platform**: Windows 11 + WSL2, GPU NVIDIA; chủ xưởng chạy trên máy mình
**Constraints**: chậm hơn chat ≤ 10 %; dừng trong 10 giây; không dựng bằng CPU
**Scale/Scope**: một máy, một lượt dựng mỗi lúc; phim khoảng 50 cảnh, 1,5 GB ảnh

## Constitution Check

| Nguyên tắc | Đạt | Ghi chú |
|---|---|---|
| VI. Không sửa `lib/` | ✓ | không đụng |
| VII. Bộ máy dựng hình | ✓ | cùng Blender, cùng phạm vi đã cho ở 085 và 086; không cài hay đóng gói Blender; thiếu thì báo. Không cần sửa hiến pháp |
| Hình do code sinh ra | ✓ | không mô hình AI |
| Người dùng duyệt | ✓ | không thêm quyền cho agent duyệt, không tự miễn lỗi |

Kiểm lại sau thiết kế: vẫn đạt.

## Các đợt

1. **Nền**: đo hộp cát thật (T001, có thể đổi R1 cho phần fframes); khoá GPU mới có thứ tự; bộ soi code bối cảnh.
2. **US1 + US3**: hàng yêu cầu, luồng dựng trong worker, đường gọi qua proxy, nối `remotion stage`, tiến độ, dừng, chạy tiếp, lỗi. Đây là bản dùng được đầu tiên.
3. **US2**: ghi chú chỉ dựng lại cảnh dính ghi chú; giữ duyệt các phần khác.
4. **US5**: nối `remotion plates` vào cùng đường.
5. **US4**: ô New film, Settings, `remotion new --look stage`, bài hướng dẫn, mục trong skill `film-make`.
6. **Nghiệm thu**: "Bánh cô Ba" trên app; một agent ngoài đọc lại code phần an toàn.

## Project Structure

```text
tools/blender/draws.py            # mới: sổ yêu cầu, luồng dựng, dừng, dọn
tools/blender/safeset.py          # mới: soi code bối cảnh
tools/blender/drawclient.py       # mới: phía việc gọi proxy
tools/blender/sets/{entry,stage}.py   # chạy bối cảnh với danh sách tên cho phép
tools/blender/{config,views}.py   # chỗ làm việc mặc định; plates qua lõi khi ở trong việc
tools/fframes/ff.py               # khoá có thứ tự, sống theo lần chạm
tools/remotion/{stageshots,cli,film}.py
tools/runner/{worker,proxy}.py    # mở luồng dựng, /internal/draw
tools/studio/studio/{activity,api_online,server}.py, web/app.js
docs/guide/, .claude/skills/film-make/SKILL.md
tests/blender/, tests/remotion/, tests/online/, tests/ui/
```

## Rủi ro

| Rủi ro | Xử lý |
|---|---|
| Hộp cát của app chặn fframes | T001 đo trước; bị chặn thì tấm nhân vật đi cùng yêu cầu qua lõi |
| Đổi `ff.lock` làm hỏng đường vẽ nhanh | giữ tên hàm và hành vi ở chat; chạy đủ test 082–084 và thử hai phim thật cùng lúc |
| Sửa `sets/*.py` làm mọi cảnh cũ thành "cũ" | tính khoá bộ dựng sao cho phần soi an toàn không vào mã băm; SC-008 so trên phim thật |
| Danh sách cho phép chặn nhầm bối cảnh đang dùng | chạy bộ soi trên mọi bối cảnh có sẵn trong test |

## Complexity Tracking

| Thêm | Vì sao cần | Cách đơn giản hơn và lý do bỏ |
|---|---|---|
| Luồng dựng trong lõi | Claude không được mở chương trình Windows; phải tắt được Blender khi việc dừng | Việc tự mở Blender: không ai dọn khi việc bị giết |
