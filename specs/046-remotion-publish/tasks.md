# Tasks: Gói đăng cho phim Remotion

**Input**: [spec.md](spec.md), [plan.md](plan.md) · Mức Nhẹ, một user story (US1)

## Phase 1: User Story 1 - Gói đăng đủ cho phim Remotion (P1)

**Goal**: `publish` của phim Remotion ra 3 thumbnail và phụ đề không có câu dưới 1 s; phim trang web không đổi.
**Independent Test**: `sh bin/studio publish whatif-new-school` không còn `thumb_not_rendered` và `subtitles_cue`.

- [X] T001 [US1] Test gộp câu ngắn ("Nothing." giữa hai câu dài cùng dòng → gộp; tổng vẫn đúng lời) và câu ngắn không gộp được (đoạn chỉ có một câu ngắn, hoặc gộp vượt 2 dòng → vẫn < 1 s; câu trước đầy → chuyển câu cuối sang) trong tests/filmcheck/test_publish.py
- [X] T002 [US1] Thêm `_merge_short(cues)` và gọi theo từng dòng lời trong `subtitle_cues` (theo đoạn, chỉ nhánh cắt từ lời đọc; FR-004, FR-005, FR-007) ở tools/filmcheck/publish.py
- [X] T003 [US1] Test trang tạm của phim Remotion: `_remotion_page` ghi `index.html` và `frame-<n>.png` từ master (khung đúng kích thước, `t` quá cuối phim lấy khung cuối) trong tests/filmcheck/test_publish.py
- [X] T004 [US1] Thêm `_remotion_page(d, pack, mp4, raw)` và nhánh Remotion trong `render_thumbs` (thay `index.html` của phim bằng trang tạm; phim trang web giữ nguyên; FR-001..003) ở tools/filmcheck/publish.py
- [X] T005 [US1] Chạy `sh bin/studio publish whatif-new-school`, xem 3 thumbnail bằng mắt, đối chiếu SC-001, SC-002

## Phase 2: Polish

- [X] T006 Ghi dòng 046 vào tools/CLAUDE.md (mục `tools/filmcheck/`) và mục "Phim Remotion" của skill .claude/skills/film-make/SKILL.md (gói đăng vẽ thumbnail từ master)
- [X] T007 Chạy `sh tests/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/remotion/run.sh`, `sh tests/ae/run.sh`, `sh tests/ui/run.sh`; đối chiếu SC-003, SC-004

## Dependencies

T001 → T002; T003 → T004; T002 và T004 → T005 → T006 → T007.
