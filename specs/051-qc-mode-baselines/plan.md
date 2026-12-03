# Implementation Plan: qc shots tăng dần giữ số đo gốc theo từng chế độ vẽ

**Branch**: `051-qc-mode-baselines` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

## Summary

Hiện `qc shots` của phim Remotion lưu một tệp số đo gốc chung. Tính năng này tách nó thành hai tệp, một cho chế độ `video` và một cho chế độ `still`:
- Mỗi lượt đọc và ghi đúng tệp của chế độ nó dùng (research R1).
- Mỗi khung lưu thêm mã ảnh. Khung chỉ được dùng lại khi ảnh trên đĩa còn đúng là ảnh đó (R2).
- Tệp chung kiểu cũ vẫn đọc được (R3).

## Technical Context

**Language/Version**: Python 3 (tools/.venv)
**Primary Dependencies**: không thêm
**Storage**: `films/<phim>/.check/shots/frames-video.json`, `frames-still.json` (thay `frames.json` của 050)
**Testing**: unittest, `tests/remotion/test_qc_incremental.py` (phim giả rmfake, Remotion, trang đo và bộ gán nhãn đều giả)
**Target Platform**: WSL2 Linux, macOS qua app
**Project Type**: công cụ dòng lệnh của xưởng
**Performance Goals**: SC-002, qc sau fix ≤ 1,5 phút trên phim 240 shot dù có lượt still chen giữa. Băm 240–1 200 ảnh nhỏ tốn dưới 1 s.
**Constraints**: kết quả tăng dần bằng `--full` (FR-005); không đổi lệnh, không đổi kết quả tier
**Scale/Scope**: một hàm đọc và một chỗ ghi trong `shotcheck.py`, cộng test

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | Đạt: spec không nêu công nghệ |
| II. Không đoán | Đạt: không còn `[NEEDS CLARIFICATION]`. Chỗ không chắc (ảnh khác, chế độ vẽ khác dự kiến) thì đo lại |
| III. MVP theo story | Đạt: một story P1, tự test được |
| IV. Đo được | Đạt: test so số shot vẽ lại và danh sách lỗi với `--full`; đo thật SC-002 |
| V. Đơn giản | Đạt: sửa trong `shotcheck.py`, không thêm mô-đun |
| VI. Thư viện gốc | Đạt: không đụng `lib/` |
| VII. Bộ máy dựng | Đạt: không đổi bộ máy hay cách vẽ |

Sau thiết kế: vẫn đạt.

## Project Structure

```text
specs/051-qc-mode-baselines/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
└── checklists/requirements.md
tools/filmcheck/shotcheck.py          # _incremental: đọc tệp theo chế độ, kiểm mã ảnh; run(): ghi tệp theo chế độ đã vẽ
tests/remotion/test_qc_incremental.py # chuỗi video → still → fix → video; ảnh khác; tệp cũ
tools/remotion/CLAUDE.md              # một dòng về hai tệp số đo gốc
```

**Structure Decision**: sửa trong mô-đun có sẵn. Không có `contracts/` vì lệnh và kết quả không đổi.

## Complexity Tracking

Không có vi phạm.
