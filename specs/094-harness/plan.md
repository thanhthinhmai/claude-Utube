# Plan: 094-harness

Python chuẩn (không thêm gói), hook của Claude Code, unittest.

| Tệp | Việc |
|---|---|
| `CLAUDE.md` | còn: luồng, luật, mức, quy trình, cấu trúc, mục lục trỏ đi |
| `docs/agent/app.md`, `phim-ae.md`, `phim-remotion.md` | dòng 14–55 cũ, chép nguyên văn |
| `.claude/settings.json` | khai hook: PreToolUse (Bash, Edit, Write, NotebookEdit), SessionStart (startup, resume, clear) |
| `.claude/hooks/guard.py` | deny: ghi vào `lib/`; `git add` cả cây hoặc thư mục (trừ `specs/NNN-x`); `git commit -a`; push lên `main`. ask: push ép, `reset --hard`, `clean -f`, `checkout/restore .`, `rm -r` cả phim/phong cách/kênh hoặc phần nguồn (không hỏi với `out`, `board`, `.rm`…), kể cả trong dữ liệu của app; `git worktree remove` khi `films/` còn phim; `gh pr create` khi chưa kiểm |
| `.claude/hooks/session_start.py` | in nhánh, tính năng, việc kế tiếp, bàn giao, số tệp chưa commit |
| `tests/changed.py`, `tests/changed.sh` | chọn bộ test theo tệp đã đổi so với `origin/main`, chạy, ghi `.studio/check.json` (mã băm từng tệp) |
| `tests/harness/` | test cho tất cả phần trên |

Quyết định:
- "Compact" không hiện trạng thái ở hook này: máy người dùng đã có hook riêng cho compact.
- So khớp lần kiểm bằng mã băm nội dung từng tệp, nên kiểm trước hay sau commit đều được.
- Hook thoát ngay khi có `STUDIO_JOB` (agent của app) và cho qua khi gặp lỗi của chính nó.
- PR chưa kiểm thì hỏi chứ không chặn: có máy thiếu gói cho một bộ test.

Hiến pháp: I, II, IV (test tự động), V (không gói mới, không tệp trạng thái mới trong git), VI (được thực thi bằng máy). Không vi phạm.

## Bảng chọn bộ test
Nguồn duy nhất: `MAP` trong `tests/changed.py`; đường dẫn không khớp dòng nào thì chạy mọi bộ.

| Đường dẫn | Bộ test |
|---|---|
| `bin/`, `library.lock` | base, online |
| `tools/filmcheck/` | filmcheck, ui, online, learn, ae, remotion, blender |
| `tools/studio/`, `tools/runner/` | ui, online, remotion |
| `tools/ae/`, `tools/blender/`, `tools/remotion/`, `tools/fframes/` | ae, blender, remotion, filmcheck, ui, online |
| `tools/style-learn/` | learn, filmcheck, online |
| `tools/render/` | render, filmcheck, online |
| `tools/license/`, `deploy/` | license, online |
| `desktop/` | ui |
| `my-styles/`, `people/`, `channels/` | render, filmcheck |
| `docs/guide/` | online |
| `.claude/`, `docs/agent/`, `CLAUDE.md` các cấp, `tests/changed.*` | harness |
| `tests/<bộ>/` | chính bộ đó |
| `specs/`, `.specify/`, `README`, `CREDITS`, `*/README.md` | không cần |

## Duyệt
2027-01-01: agent Opus độc lập duyệt thay người dùng, yêu cầu 9 chỉnh sửa, đã nhận cả 9 (hai bản này là bản đã chỉnh).

## Kết quả đo (2027-01-01)
- SC-001: 7.423 byte (trước 22.214). SC-002: 0 dòng mất. SC-003–SC-005: `tests/harness`.
- Chấm lại 16.791 lượt lệnh Bash của các phiên cũ bằng `guard.py` (không chạy lệnh): khoảng 50 lượt bị chặn hoặc hỏi, chủ yếu là xoá cả thư mục phim và `git add` cả thư mục.
- Phiên Claude Code thật: `git add -A` bị hook chặn trước khi chạy.
