# Quickstart: 048

1. Test: `sh tests/remotion/run.sh` (có `test_selfcheck.py`: thiếu, trượt, cũ, đạt; phim không whatif không bị chặn), rồi `sh tests/run.sh`, `sh tests/filmcheck/run.sh`.
2. Thử tay trên phim mẫu:
   ```sh
   sh bin/studio remotion new wi-try --whatif
   sh bin/studio remotion render wi-try --no-mix      # → mã 1, "self-check not passed"
   sh bin/studio remotion selfcheck wi-try --init
   sh bin/studio remotion selfcheck wi-try --pass all
   sh bin/studio remotion render wi-try --no-mix      # → chạy
   # sửa S2 trong films/wi-try/episode/shots.tsx
   sh bin/studio remotion fix wi-try S2               # → mã 1, "S2 stale"
   ```
3. Kiểm `tools/remotion/refs/` có 5 tệp trùng `films/whatif-dark/wi-skill/references/` (`diff -r`).
4. Đọc mục "What If Remotion" trong `.claude/skills/film-make/SKILL.md`: 8 bước, tệp đọc, lệnh, điều kiện qua bước, hai chỗ hỏi credit.
