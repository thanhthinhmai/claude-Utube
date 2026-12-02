# Implementation Plan: Luồng What If theo template 8 bước

**Branch**: `048-wi-template-flow` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md) | **Mức**: Nhẹ

## Summary

Đưa tri thức của skill What If gốc vào git (`tools/remotion/refs/`), thêm lệnh `remotion selfcheck` ghi và kiểm kết quả tự soi 11 điểm theo dấu từng shot, chặn `remotion render`, `remotion fix` và `remotion wi … master` của phim `method: "whatif"` khi tự soi chưa đạt hoặc đã cũ, và viết mục "What If Remotion" 8 bước trong skill `film-make` (tự duyệt điểm, chỉ dừng hỏi credit ở Voice và Sound, mặc định 15–25 s, báo credit khi giao). Không sửa `tools/remotion/wi/` và `tools/filmcheck/points.py`.

## Technical Context

**Language/Version**: Python 3 (tools/.venv), như `tools/remotion/cli.py`
**Primary Dependencies**: không thêm; dùng lại `film.py` (`shot_hashes`, `_hash_files`), `points` CLI có sẵn
**Storage**: `films/<phim>/selfcheck.json` (ngoài `episode/` để không đổi `film_hash`)
**Testing**: `tests/remotion/run.sh` (unittest, không mạng, không tốn tiền) + 3 bộ chung
**Target Platform**: WSL2/Linux, macOS (như xưởng)
**Project Type**: CLI nội bộ + skill
**Performance Goals**: `remotion selfcheck` < 1 s (chỉ đọc tệp, băm code)
**Constraints**: không sửa `wi/` (Q3 của 044), không sửa `points.py` (nguồn duyệt giữ `chat`, người duyệt `--by claude-auto`)
**Scale/Scope**: ~6 tệp sửa/thêm + 5 tệp tham chiếu chép nguyên

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | ✓ spec 048 có 3 câu làm rõ đã ghi |
| II. Không đoán | ✓ 3 lựa chọn do người dùng chốt (tự chạy, 15–25 s, luôn hỏi credit) |
| III. MVP trước | ✓ US1/US2 P1 dùng chung chốt chặn; US3 chép tệp |
| IV. Đo được | ✓ chốt chặn kiểm bằng test 4 trường hợp; SC đo được |
| V. Đơn giản | ✓ một lệnh mới, một tệp JSON, không đổi định dạng cũ |
| VI. Thư viện gốc giữ nguyên | ✓ không đụng `lib/`; `wi/` cũng giữ nguyên |
| VII. Ba bộ máy | ✓ chỉ phim Remotion; không thêm bộ máy |
| VIII. Học bằng đo | ✓ luật lấy từ tài liệu đo của template |
| IX. Spec-kit cho phần mềm | ✓ đây là công cụ; phim vẫn đi luồng làm phim |
| Bản quyền | ✓ tài liệu MIT (FreshStack) đã có trong `CREDITS`; thêm dòng cho `refs/`. Nhân vật và câu chuyện nguyên bản (luật của template) |

Không vi phạm. Kiểm lại sau thiết kế: không đổi.

## Project Structure

### Documentation (this feature)

```text
specs/048-wi-template-flow/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/cli.md
└── checklists/requirements.md
```

### Source Code

```text
tools/remotion/
├── refs/                  # MỚI: formula.md look.md kit.md sound.md traps.md (chép nguyên) + README.md (nguồn, giấy phép, bảng đổi đường dẫn)
├── selfcheck.py           # MỚI: 11 điểm, init/status/gate theo dấu shot
├── cli.py                 # sửa: lệnh `selfcheck`, chặn render/fix/wi master khi method whatif; `new --whatif`
└── CLAUDE.md              # sửa: lệnh và bẫy mới
.claude/skills/film-make/SKILL.md   # sửa: mục "What If Remotion (specs/048)"
CLAUDE.md                            # sửa: một dòng ở mục Phim Remotion
CREDITS                              # sửa: refs/ thuộc wi-skill MIT
tests/remotion/test_selfcheck.py     # MỚI
```

**Structure Decision**: mọi hành vi mới nằm trong `tools/remotion/` cạnh lớp bọc `cli.py`, đúng bẫy "Không sửa wi/, bọc ở cli.py".

## Complexity Tracking

Không có.
