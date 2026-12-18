# Implementation Plan: Duyệt Board theo từng phần cho phim Remotion

**Branch**: `075-board-parts` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md) | **Mức**: Nhẹ

## Summary

Phim Remotion có Board được khai báo chia phần trong `episode.json → board.parts`. Mỗi phần có:
- dấu riêng, tính từ dấu các shot của phần, kết quả soi và ghi chú mở;
- lượt gửi riêng và lần duyệt riêng, lưu cạnh các lần duyệt điểm (`checks.json → reviews.approved["board@P1"]`).

Điểm `board` của phim chia phần được tính là "đã duyệt" khi mọi phần đã duyệt và dấu còn khớp. Cổng của `remotion fix` chỉ xét các phần chứa shot được dựng. App hiện playlist theo phần (dùng hàng nút nhóm vừa làm), có trạng thái và nút "Approve P1" cho phần đang mở. Phim không khai báo chia phần không đổi gì.

## Technical Context

- **Language**: Python 3 (tools/filmcheck, tools/remotion, tools/studio), JavaScript thuần (app.js, @ts-check).
- **Storage**: tệp JSON của phim, không thêm phụ thuộc:
  - `episode.json` (khai báo);
  - `board/board.json` (lượt gửi theo phần);
  - `checks.json → reviews` (lần duyệt).
- **Testing**: unittest. Thêm `tests/filmcheck/test_board_parts.py`; chạy `sh tests/filmcheck/run.sh`, `tests/remotion/run.sh`, `tests/ui/run.sh`, `tests/run.sh`.
- **Constraints**:
  - phim không chia phần và Board AE ra cùng kết quả như trước;
  - không sửa `refs/`, `wi/`, `lib/`.

## Constitution Check

- **VI (không sửa lib/)**: đạt.
- **VII (một bộ máy mỗi phim)**: đạt; chỉ áp cho phim Remotion.
- Không thêm dịch vụ hay khoá mới.

## Design

### Khai báo (`episode.json → board.parts`)
- `"chapters"`: mỗi chương là một phần, tên là tên chương, id là id chương (C01…).
- `{"P1": "S1-S60", "P2": "S61-S120", …}`: dải theo thứ tự shot trong `timeline.json`. Có thể kèm tên: `{"P1": {"shots": "S1-S60", "title": "The dishes"}}`.
- Kiểm cấu hình: shot không thuộc phần nào hoặc thuộc hai phần thì báo lỗi `BoardError(code="parts")`, nêu shot.

`board.parts` nằm trong khối `board` của `episode.json`, cùng chỗ với `board.frames`. Theo specs/054, `episode.json` vào dấu chung, nên đổi khai báo sẽ làm Board phải soi lại một lần. Chấp nhận được.

### Mô-đun mới `tools/filmcheck/boardparts.py`
- `parts(d) -> dict | None`: `{pid: {"title", "shots"}}` theo thứ tự.
- `of_shots(d, shots) -> [pid]`.
- `fingerprint(d, pid)`: sha của danh sách shot, `src_sha` và `items.ok` của từng shot trong phần, và ghi chú mở của các shot đó.
- `problems(d, pid)`: `board.problems` lọc theo shot của phần.
- `state(d, pid, pending=False)`: `not_reached | ready | waiting | approved | stale`.
- `send(d, pid)`: ghi `board.json → parts[pid] = {round, sent_at}`.
- `approve(d, pid, source, by, base)`: `(code, why)` như `points.approve`, ghi `reviews.approved["board@<pid>"]`.
- `gate(d, shots=None) -> [lý do]`: `shots=None` nghĩa là mọi phần.
- `summary(d)`: cho app, `[{id, title, shots, state, block, remind, approved_at}]`.

### Nối vào code cũ
- `points.state(d, "board")`: phim chia phần thì là `approved` khi mọi phần `approved`, và `stale` khi có phần đã duyệt bị đổi.
- `points.approve(d, "board")`: phim chia phần thì duyệt mọi phần đang sạch; phần còn lỗi thì trả lý do.
- `points.gate(d, "board")` giữ nguyên, nhờ `state`.
- `remotion/cli.py` `_board_gate(doc, shots=None)`:
  - `fix` truyền danh sách shot;
  - phim chia phần gọi `boardparts.gate(d, shots)`;
  - `render` toàn phim truyền `None`, nghĩa là mọi phần.
- `boardcli`:
  - `board status|send <phim> --part P1`;
  - `board parts <phim>` in bảng phần.
- `filmcheck/cli.py`: `point approve <phim> board --part P1`.
- `edit.py`: op `board-part-approve` (point `board`, base là dấu của phần) cho nút trên app; chỉ chủ xưởng dùng (`source=ui`).
- `filmsteps.board_block`:
  - thêm `parts` (summary) và mã phần của mỗi shot (`part`);
  - khi có `parts`, các nhóm của app là các phần, thay cho chương.
- `app.js`:
  - nhóm lấy từ `bb.parts` nếu có, nếu không thì từ `bb.chapters`;
  - nút nhóm hiện trạng thái (✓ approved, ↻ again);
  - đầu khung hiện "Approve <part>", bật khi phần sạch, chưa duyệt và không có ghi chú mở; nút gọi `sendEdit("board", "board-part-approve", {part}, base)`.
- `worker.py`: lời nhắn sửa ghi chú Board của phim Remotion thêm một câu: "Phim chia phần: phần đã duyệt mà không có ghi chú thì không đụng tới".

### Không đổi
- `board build/check`, 15 mục, ảnh lật, ghi chú và lượt gửi Claude.
- Board AE.
- Phim không có `board.parts`.

## Testing

`tests/filmcheck/test_board_parts.py`, trên một phim Remotion giả 4 shot (như `tests/filmcheck/test_board.py`):
1. Không khai báo: `boardparts.parts` là `None`, và `points.state/gate` như trước.
2. Hai phần: duyệt P1, rồi đổi dấu một shot của P2: P1 vẫn `approved`, P2 thành `stale` (nếu đã duyệt).
3. Cổng: `gate(["S1"])` qua khi P1 đã duyệt; `gate(["S3"])` nêu P2; `gate(None)` nêu P2.
4. Cấu hình sai: shot thiếu và shot trùng đều báo lỗi.
5. `points.approve(board)` duyệt mọi phần sạch; ghi chú mở ở P2 chặn P2, không chặn P1.
6. `"chapters"`: phần lấy theo chương.

Thử thật:
- coin-flip-sheet với `board.parts = {"Characters": "S1-S10", "Sets": "S11-S30"}`: duyệt Characters trên app, kiểm `fix S2` được và `fix S12` bị từ chối.
- coin-flip P1: khai báo `"P1": "S1-S60"` khi bắt đầu làm từng đoạn.
