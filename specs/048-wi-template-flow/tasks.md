# Tasks: 048 What If theo template 8 bước

## Phase 1: Setup
- [X] T001 Chép nguyên 5 tệp `films/whatif-dark/wi-skill/references/*.md` vào `tools/remotion/refs/`, viết `tools/remotion/refs/README.md` (nguồn, MIT, bảng đổi đường dẫn template → xưởng)
- [X] T002 Thêm dòng `tools/remotion/refs/` vào mục wi-skill của `CREDITS`

## Phase 2: US2 – chốt chặn tự soi (P1)
- [X] T003 [US2] Viết test `tests/remotion/test_selfcheck.py`: thiếu, trượt, cũ (đổi mã S2), đạt; `fix` chỉ xét shot nêu tên; phim không whatif không bị chặn; `--init` giữ shot khớp
- [X] T004 [US2] Viết `tools/remotion/selfcheck.py`: 11 mã điểm, `sig` theo research R1, `init/status/set/pass_all/gate`
- [X] T005 [US2] Sửa `tools/remotion/cli.py`: lệnh `selfcheck`, chặn `render`/`fix`/`wi master` khi `method: "whatif"`, `new --whatif`
- [X] T006 [US2] Chạy `sh tests/remotion/run.sh` tới khi đạt

## Phase 3: US1 + US3 – luồng 8 bước và tài liệu (P1/P2)
- [X] T007 [US1] Mục "What If Remotion (specs/048)" trong `.claude/skills/film-make/SKILL.md`: 8 bước, tệp `refs/` đọc ở mỗi bước, lệnh, điều kiện qua bước, tự duyệt `--by claude-auto` (trừ `auto_review: false`), hai chỗ hỏi credit (Voice `--yes`, Sound `STUDIO_RM_PAID=1` sau `sfx --dry`), 15–25 s mặc định, phim dài theo phần, báo credit khi giao
- [X] T008 [P] [US3] Sửa `tools/remotion/CLAUDE.md` (lệnh `selfcheck`, `refs/`, bẫy) và `CLAUDE.md` gốc (một dòng ở mục Phim Remotion)

## Phase 4: Polish
- [X] T009 Chạy `sh tests/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/remotion/run.sh`; đối chiếu SC-002, SC-005, SC-006

## Phase 5: Bổ sung từ phim thử whatif-nghe-y-nghi (2026-12-02)
- [X] T010 [US1] Nhịp What If (FR-016): `rhythm.WHATIF`, `measure()` đọc ngưỡng theo phong cách, `stylerefs.load()` gộp nhịp cho phim `method: "whatif"`; test `tests/filmcheck/test_rhythm.py`
- [X] T011 [US1] `wi stills` qua `render.mjs` (`_stills` trong `tools/remotion/cli.py`, `engine.run(comp=…)`)
- [X] T012 [US1] `wi master` luôn `--skip-render`, từ chối khi chưa có bản dựng; skill bước 6 dùng `remotion render --no-mix`
- [X] T013 [US3] Bẫy eleven_v3, khoá không có quyền lịch sử, nhịp What If trong `tools/remotion/CLAUDE.md`
- [X] T014 Chạy lại `sh tests/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/remotion/run.sh`
