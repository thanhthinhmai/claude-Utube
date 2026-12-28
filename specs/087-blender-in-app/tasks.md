# Tasks: Blender trong app

**Input**: [spec.md](spec.md), [plan.md](plan.md), [research.md](research.md), [data-model.md](data-model.md), [contracts/draw-api.md](contracts/draw-api.md)

## Phase 1: Setup

- [x] T001 Đo hộp cát thật của Claude Code (không gọi mô hình): gọi `studio-ff.exe` và `blender.exe` từ trong đó; ghi kết quả vào `specs/087-blender-in-app/research.md` R1
- [x] T002 [P] Ghi mã băm theo dõi của các phim thật trước khi sửa code, để so SC-008, bằng script trong scratchpad

## Phase 2: Nền (chặn mọi story)

- [x] T003 Khoá GPU có thứ tự trong `tools/fframes/ff.py`: chủ khoá chạm tệp mỗi 5 giây, quá 30 giây là đã mất, phiếu chờ theo thứ tự đến, `token` thay số tiến trình; giữ tên `lock`, `unlock`, `busy`; chat chờ tối đa 10 phút, việc của app chờ không giới hạn (FR-006)
- [x] T004 Test khoá trong `tests/remotion/test_ffstills.py` và `tests/blender/test_gpulock.py`: thứ tự, chủ chết, hai tiến trình, bước con dùng `token` của bước cha
- [x] T005 [P] Bộ soi `tools/blender/safeset.py` theo research R6 chạy ở lõi trước khi vẽ (`tools/blender/drawrun.py`), không đổi mã băm bộ dựng của phim cũ (FR-016)
- [x] T006 [P] Test `tests/blender/test_safeset.py`: các mẫu lách luật đều bị chặn, mọi bối cảnh có sẵn đều qua
- [x] T007 Chỗ làm việc mặc định `%LOCALAPPDATA%\claude-utube\blender` và `ready()` (phiên bản, GPU, lý do) trong `tools/blender/config.py` (FR-011, FR-012)

## Phase 3: User Story 1, dựng trong việc của app (P1)

**Kiểm độc lập**: phim hai cảnh không ảnh, việc của app chạy tới Board thì có hình.

- [x] T008 [US1] Sổ yêu cầu và luồng dựng `tools/blender/draws.py` theo data-model: tạo, xếp hàng, chép vào chỗ làm việc, chạy Blender, chép ảnh về, tiến độ, nhường GPU (FR-004, FR-007, FR-009)
- [x] T009 [US1] Đường gọi `/internal/draw` trong `tools/runner/proxy.py` theo contract; chỉ nhận tên cảnh (FR-017)
- [x] T010 [US1] Mở và đóng luồng dựng trong `tools/runner/worker.py`
- [x] T011 [US1] Phía việc `tools/blender/drawclient.py`; `tools/remotion/stageshots.py` dùng nó thay `draw_set` khi ở trong việc và bỏ chỗ từ chối (FR-001, FR-002, FR-003, FR-005)
- [x] T012 [US1] Dòng tiến độ và dòng chờ GPU trên trang việc: `tools/studio/studio/activity.py`, `tools/studio/studio/web/app.js` (FR-009)
- [x] T013 [US1] Test `tests/online/test_draw_api.py` với Blender giả: chỉ dựng cảnh thiếu, việc khác không xem được, tên lạ và đường dẫn bị từ chối

## Phase 4: User Story 3, dừng, chạy tiếp, lỗi (P1)

- [x] T014 [US3] Dừng trong `tools/blender/draws.py`: việc dừng, hỏng hoặc bị xoá thì tắt đúng Blender của nó trong 10 giây; lõi khởi động lại thì dọn tiến trình mồ côi của chính nó (FR-008)
- [x] T015 [US3] Chạy tiếp từ khung đã có; mỗi mã lỗi có lời và cách sửa (FR-010) trong `tools/blender/draws.py`
- [x] T016 [US3] Test dừng, chạy tiếp, từng mã lỗi trong `tests/online/test_draw_api.py`

## Phase 5: User Story 2, ghi chú (P1)

- [x] T017 [US2] Lời dặn cho Claude khi nhận ghi chú trên phim có cảnh 3D trong `tools/runner/worker.py`: cảnh nào, dựng lại bằng lệnh nào, báo số cảnh khi đổi bối cảnh chung (FR-013)
- [x] T018 [US2] Test trong `tests/remotion/test_stageapp.py`: sửa một cảnh, ảnh cảnh khác giữ từng byte, phần không đổi giữ duyệt, bản trước còn (FR-014, FR-015, SC-003)

## Phase 6: User Story 5, ảnh nền (P2)

- [x] T019 [US5] `tools/blender/views.py` đi qua lõi khi ở trong việc; test trong `tests/blender/test_views.py`

## Phase 7: User Story 4, tạo phim từ app (P2)

- [x] T020 [US4] `remotion new --look stage` với nhân vật, bối cảnh, một cảnh mẫu trong `tools/remotion/film.py`, `tools/remotion/cli.py`; test trong `tests/remotion/`
- [x] T021 [US4] Ô New film, trạng thái Blender ở `/api/v1/me`, khối Blender trong Settings (chỉ chủ xưởng): `tools/studio/studio/api_online.py`, `web/app.js`; test `tests/online/`, `tests/ui/` (FR-011, FR-012, FR-020)
- [x] T022 [US4] Lời dặn làm phim kiểu này trong `tools/runner/agent.py` và mục trong `.claude/skills/film-make/SKILL.md`

## Phase 8: Hoàn thiện

- [x] T023 [P] Tài liệu: `docs/guide/` (FR-021), `CLAUDE.md`, `tools/CLAUDE.md`, `tools/remotion/CLAUDE.md`, `tools/fframes/CLAUDE.md`
- [x] T024 Agent ngoài đọc lại phần an toàn (T005, T008, T009); sửa lỗi thật
- [x] T025 Đo thật trên GPU: SC-002, SC-004, SC-005, SC-007 (5 lần)
- [x] T026 Mọi bộ test; so mã băm phim cũ (SC-008)
- [ ] T027 Nghiệm thu SC-001: "Bánh cô Ba" từ đầu đến cuối trên app

## Thứ tự

Phase 2 → US1 → US3 → US2, US5, US4 (độc lập nhau) → Phase 8. Bản dùng được đầu tiên: hết US3. Song song: T001 và T002; T005/T006 cùng T003.
