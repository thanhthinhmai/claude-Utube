# Plan: 095-film-skill-split
Chỉ chuyển văn bản và sửa đường dẫn trong `tools/runner/agent.py`; không đổi lệnh hay luật.

| Tệp trong `.claude/skills/film-make/` | Nội dung |
|---|---|
| `SKILL.md` | luồng chung (kịch bản, kiểm tầng, gói đăng, sửa ghi chú, ghi việc), bảng chỉ chỗ, lệnh |
| `channels.md` | 2a Kênh, 2b Chọn đề |
| `page-film.md` | bộ dựng, bộ dựng SVG, người thật, template tay nghề, tay nghề đo được |
| `after-effects.md` | Phim After Effects |
| `remotion.md` | Phim Remotion, người lớn và kiểu áo, dáng đi nhìn thẳng, diễn xuất v2 |
| `what-if.md` | What If Remotion, tập What If dài |
| `follow-reference.md` | Theo một video mẫu |
| `stage.md` | Người phẳng trong bối cảnh 3D |
| `app-workflow.md` | Quy trình đầy đủ trên app, agent duyệt |

Test ở `tests/harness`. Hiến pháp: không vi phạm. Nhánh 092 sửa hai dòng ở mục "Người phẳng…": khi gộp thì đưa vào `stage.md`.

Kèm theo: `tests/changed.py` chạy tối đa 3 bộ cùng lúc, đầu ra ghi ở `.studio/check-<bộ>.log`.
