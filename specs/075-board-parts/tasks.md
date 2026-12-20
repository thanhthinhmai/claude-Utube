# Tasks: Duyệt Board theo từng phần cho phim Remotion

**Input**: [plan.md](plan.md), [spec.md](spec.md) · Mức Nhẹ

## Phase 1: Foundational

- [x] T001 Viết `tools/filmcheck/boardparts.py`:
  - `parts(d)` đọc khai báo `"chapters"` hoặc dải `S1-S60`, kiểm shot thiếu và trùng;
  - `of_shots`, `fingerprint(d, pid)`, `problems(d, pid)`, `state(d, pid, pending)`, `send`, `approve`, `gate(d, shots)`, `summary(d)`.
- [x] T002 Viết test `tests/remotion/test_board_parts.py` theo 6 ca của plan.md.

## Phase 2: User Story 1 - Duyệt và dựng từng phần (P1)

- [x] T003 [US1] Nối `points.state|approve` cho điểm `board` của phim chia phần, trong `tools/filmcheck/points.py`.
- [x] T004 [US1] `_board_gate(doc, shots)` trong `tools/remotion/cli.py`: `fix` truyền shot, `render` truyền mọi phần.
- [x] T005 [US1] Dòng lệnh:
  - `board status|send --part`, `board parts` trong `tools/filmcheck/boardcli.py`;
  - `point approve … --part` trong `tools/filmcheck/cli.py`.
- [x] T006 [US1] Op `board-part-approve` trong `tools/filmcheck/edit.py`.
- [x] T007 [US1] `board_block` thêm `parts` và `part` cho mỗi shot, trong `tools/studio/studio/filmsteps.py`.
- [x] T008 [US1] Giao diện trong `tools/studio/studio/web/app.js` và `style.css`:
  - nhóm theo phần, có trạng thái;
  - nút "Approve <part>".
- [x] T009 [US1] Thêm câu về phần đã duyệt vào lời nhắn sửa Board, trong `tools/runner/worker.py`.

## Phase 3: User Story 2 - Phim cũ không đổi (P1)

- [x] T010 [US2] Test: phim Remotion có Board mà không chia phần, và phim AE: `state`, `gate`, `fingerprint` y như trước. Thêm vào `tests/remotion/test_board_parts.py`.

## Phase 4: Polish

- [x] T011 Tài liệu:
  - mục "Board theo phần" trong `tools/remotion/CLAUDE.md`;
  - skill `film-make`;
  - `docs/guide/06-video-remotion.md`.
- [x] T012 Chạy `sh tests/filmcheck/run.sh`, `sh tests/remotion/run.sh`, `sh tests/ui/run.sh`, `sh tests/run.sh`.
- [x] T013 Thử thật trên coin-flip-sheet: hai phần Characters và Sets, duyệt một phần trên app, kiểm cổng `fix`.

## Thêm (FR-010): ảnh trong ghi chú Board, copy sang chat

- [x] T014 `tools/filmcheck/board.py` (`save_image`, `note_add(images=)`), `edit.py` (`board-note-add` nhận `images`), `boardcli.py` (`note list` in `picture:`).
- [x] T015 `POST /jobs/{id}/board/notes/images` trong `tools/studio/studio/server.py`; `donesofar.ALLOWED` cho `board/note-images/`; `apidocs/01-jobs.json`; `specs/003-studio-ui/contracts/api-v1.md`.
- [x] T016 `app.js`/`style.css`: dán ảnh, "Add picture", ảnh trong danh sách ghi chú; "Copy notes"/"Copy picture" ngay dưới dải ảnh.
- [x] T017 Lời dặn của worker và skill `film-make`: mở ảnh kèm ghi chú.
- [x] T018 Test: `tests/filmcheck/test_board.py::test_note_pictures`, `tests/ui/test_board_api.py::test_note_pictures`.

## Thêm (FR-011): giữ lần duyệt khi hình không đổi

- [x] T019 `tools/filmcheck/boardparts.py`: `approve` lưu `board/.approved/<phần>.json` (bản xám 1/12 mỗi ảnh, dấu soi + ghi chú); `state` gọi `_carry` khi dấu khác; nhớ dấu đã so mà khác (`no`).
- [x] T020 Test `tests/remotion/test_board_parts.py::SamePicture` (ảnh giống giữ duyệt, ảnh khác, ảnh cũ, soi đổi, duyệt cũ không có bản lưu).
- [x] T021 Tài liệu `tools/remotion/CLAUDE.md`; chạy đủ bộ test.

## Thêm (FR-012): video từng shot trên Board

- [x] T022 `tools/filmcheck/board.py` (`cut_clips`, `clip` trong `summary`), `boardcli.py` (`board clips`), `studio/filmsteps.py`, `donesofar.ALLOWED` (`board/clips/`), `app.js`/`style.css` (trình phát dưới dải ảnh).
- [x] T023 Test `tests/remotion/test_board.py::Clips`; tài liệu; chạy bộ test.
