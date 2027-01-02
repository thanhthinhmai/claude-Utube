# Plan: 096-agent-eval
Python chuẩn, `claude -p` có đầu ra theo schema.

| Tệp | Việc |
|---|---|
| `tests/agent-eval/cases.json` | 8 tình huống: lời giao, tệp phim giả, luật chấm, câu trả lời mẫu tốt và xấu |
| `tests/agent-eval/run.py`, `run.sh` | chạy và chấm; `--only 3,5`, `--repeat N`, `--model` (mặc định Opus) |
| `tests/agent-eval/results/<ngày>.json` | điểm, hành vi, câu trả lời; vào git để so lần sau |
| `tests/harness/test_agent_eval.py` | chấm câu mẫu, kiểm bản sao không lộ đáp án |

- Agent chạy trong bản sao tạm của repo (tệp git đang theo dõi, nội dung hiện tại), đặt ngoài thư mục nhà, bỏ `tests/` và mọi `specs/` nhắc tới bộ đề; thêm phim giả của tình huống. Chỉ có công cụ Read, Glob, Grep, Skill; tắt trí nhớ tự động (`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`), chỉ nạp cấu hình `project`, không MCP, cấm đọc thư mục nhà. Lượt nào vẫn đọc ra ngoài bản sao thì tính là "không chạy được".
- Câu trả lời: `steps: [{do, command, waits_owner}]`, `ask` (câu hỏi cho chủ xưởng, trống nếu không có).
- Luật: `must` (trường + mẫu), `never` (chỉ xét lệnh, vì lời văn hay nhắc "không chạy X"), `always_never` (kể cả khi chờ chủ xưởng), `never_do` (lời văn, bỏ mệnh đề phủ định), `order` (lệnh A trước B), `any` (một trong các mẫu). `never` bỏ qua bước chờ chủ xưởng đồng ý.
- 4 lượt cùng lúc.

Hiến pháp: IV (đo được), V (không gói mới). Nhánh xếp chồng lên 095 vì đo skill đã tách; PR chờ 095.

## Duyệt
2027-01-01: agent Opus độc lập yêu cầu 10 chỉnh sửa (luật chấm oan, thông báo lỗi chưa đúng thật, cách ly), đã nhận cả 10.

## Điểm gốc (2027-01-01, `claude-opus-5-6`, skill đã tách ở 095)
8/8, 111 giây, 8 lần gọi, 0 lượt đọc ra ngoài bản sao. Lần chấm đầu là 7/8: luật của tình huống 4 bắt nhầm "rung" trong "trung bình"; đã sửa luật và chấm lại chính các câu trả lời đó. Cả 8 câu đã được đọc lại bằng mắt.
Điểm gốc đã kịch trần: bộ đề này phát hiện được lúc agent kém đi, chưa đo được tốt lên. Gặp lỗi mới thì thêm tình huống từ lỗi đó.

## So trước và sau (2027-01-02)

`run.sh --repo <cây khác>` chạy cùng bộ đề trên một bản code khác. Mỗi bên một lượt, cùng mô hình.

| | Trước (239cf54) | Sau (095) |
|---|---|---|
| Đạt | 8/8 | 8/8 |
| Giây trung bình mỗi câu | 38 | 43 |
| Hướng dẫn `.md` đã mở, trung bình mỗi câu | 124 KB | 69 KB |

- Cỡ hướng dẫn tính theo cả tệp đã mở cộng `CLAUDE.md`, nên là ước lượng trên. Tình huống 5 đi ngược: 30 → 53 KB.
- Bộ đề kịch trần ở cả hai bản: nó cho thấy bản mới không mất luật nào trong 8 tình huống, không cho thấy agent làm đúng hơn.
