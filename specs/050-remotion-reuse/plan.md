# Implementation Plan: Phim Remotion không dựng lại thứ không đổi

**Branch**: `050-remotion-reuse` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

## Summary

Bốn thay đổi trong công cụ của phim Remotion, mỗi thay đổi tự kiểm chứng được:

1. Lệnh `render` so khoá hình chung và mã từng shot với hồ sơ dựng. Nếu không có gì đổi thì dùng lại video thô. Nếu có shot đổi thì chỉ vẽ các shot đó, theo đường của `fix`.
2. Phần tiếng được lưu theo khoá của các đầu vào tiếng.
3. Lưới chuyển động giải mã video một lượt.
4. qc shots chỉ vẽ, đo và gán nhãn lại các shot đổi cùng shot kề bên, rồi chạy luật toàn phim trên số đo gộp.

Nguyên tắc chung: không chắc thì dựng lại như cũ (research R1–R5).

## Technical Context

**Language/Version**: Python 3 (tools/.venv), Node chỉ qua `render.mjs` và `shots.mjs` hiện có (không sửa)
**Primary Dependencies**: ffmpeg/ffprobe, Remotion 4.0.530 (đã ghim, không đổi), Pillow (motiongrid)
**Storage**: tệp JSON trong thư mục phim (`out/build.json`, `out/.cache/`, `.check/shots/frames.json`, `.check/labels.json`)
**Testing**: unittest. `tests/remotion` dùng `rmfake.py` (FakeEngine, `frame_md5`); `tests/filmcheck` dùng phim giả
**Target Platform**: WSL2 Linux (GPU qua Chrome headful trên WSLg), macOS qua app
**Project Type**: công cụ dòng lệnh của xưởng
**Performance Goals**: SC-001…SC-005 (master không đổi ≤ 1 phút vẽ; fix 2 shot ≤ 3 phút; lưới cả phim ≤ 10 phút; qc sau fix ≤ 1,5 phút)
**Constraints**:
- Kết quả phải giống từng khung và từng mẫu tiếng với dựng mới.
- Không đưa âm thanh vào mô hình.
- Không sửa `lib/`.
**Scale/Scope**: phim tới ~250 shot, ~17 000 khung, video thô ~1 GB

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | Đạt: spec không nêu công nghệ; công nghệ chỉ có trong plan |
| II. Không đoán | Đạt: không còn `[NEEDS CLARIFICATION]`. Chỗ không chắc trong code thì dựng lại |
| III. MVP theo story | Đạt: US1 (P1) tự chạy và tự test được; US2–US4 độc lập |
| IV. Đo được | Đạt: SC có số. Test so md5 từng khung, byte tiếng, danh sách lỗi qc. Có bước đo thật trong quickstart |
| V. Đơn giản | Đạt: dùng lại `fix()`, `splice`, `shot_hashes` có sẵn. Không thêm lớp mới. Chỉ thêm một tệp cache và một tệp số đo |
| VI. Thư viện gốc | Đạt: không đụng `lib/` |
| VII. Bộ máy dựng | Đạt: không đổi bộ máy, bản Remotion hay GPU. Phim AE, trang web và Blender không đổi (FR-014) |
| VIII, IX | Không liên quan |
| Bản quyền (Sonniss) | Đạt: chỉ băm byte tệp tiếng |

Sau thiết kế: vẫn đạt, không có vi phạm.

## Project Structure

### Documentation (this feature)

```text
specs/050-remotion-reuse/
├── spec.md, plan.md, research.md, data-model.md, quickstart.md
├── contracts/cli.md
└── checklists/requirements.md
```

### Source Code (repository root)

```text
tools/remotion/
├── film.py          # + reuse_key(doc), audio_key(doc), audio_cacheable(doc)
├── fixer.py         # render(): nhánh dùng lại (gọi fix nội bộ); sound(): cache; hồ sơ thêm khoá (data-model)
├── cli.py           # cmd_render in dòng reuse; cmd_fix in dòng sound
├── wi/motiongrid.py # một lượt giải mã (R3)
└── CLAUDE.md        # ghi cách dùng lại và khi nào dùng --fresh
tools/filmcheck/
├── shotcheck.py     # run(): tăng dần cho phim Remotion (R4); frames.json
├── cli.py           # qc shots --full
└── (labels trong shotcheck.shot_grammar: gán nhãn theo shot)
tests/remotion/test_reuse.py, tests/remotion/test_motiongrid.py
tests/filmcheck/test_shots_incremental.py
.claude/skills/film-make/SKILL.md   # mục Remotion: nháp → master dùng lại; quy trình gom lỗi
```

**Structure Decision**: sửa trong các mô-đun có sẵn. Không thêm mô-đun mới, trừ các tệp test.

## Thứ tự làm

1. US1, P1, gồm `film.reuse_key`, nhánh dùng lại trong `render`, hồ sơ và test.
2. US2, gồm `audio_key`, cache trong `sound()` và test.
3. US3, gồm motiongrid và test so với cách cũ.
4. US4, gồm `frames.json`, tập đo lại, nhãn theo shot, `--full`, test so với đầy đủ, và đo thật.
5. Tài liệu và đo thật theo quickstart.

## Complexity Tracking

Không có vi phạm hiến pháp cần giải thích.
