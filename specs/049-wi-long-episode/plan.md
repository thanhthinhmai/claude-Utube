# Implementation Plan: Tập What If dài, một phim nhiều chương

**Branch**: `049-wi-long-episode` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md) | **Mức**: Đầy đủ

## Summary

Tập What If dài là phim Remotion `method: "whatif"` có `chapters` trong `episode.json`. Mô-đun mới
`tools/remotion/longep.py`, gọi từ `cli.py`, làm năm việc quanh các bước `wi/` giữ nguyên:

1. **Giọng theo chương.** Mỗi chương là một tập con trên sân khấu, đọc bằng `wi/voice.py`; mỗi chương cache riêng. Mốc từ được sửa bằng năng lượng tiếng (bẫy eleven_v3). Các chương được ghép thành `public/voice.wav` và `episode/words.json` liền, kèm `episode/chapters.json` ghi khoảng giây của mỗi chương.
2. **Luật nhịp phim dài.** `rhythm.WHATIF_LONG`: 90 s đầu nhanh, phần sau chậm hơn, shot dài tới 12 s.
3. **Storyboard và tự soi theo chương.** `wi stills|board --chapter`, `selfcheck --chapter`, và trạng thái tóm theo chương.
4. **Nhạc theo tâm trạng.** Sinh 3–4 đoạn 60–120 s bằng ElevenLabs Music, có cờ trả phí và `--dry`. Các đoạn được nối thành một "bed" dài bằng cả tập, đặt vào thư viện dưới tên một clip, để `wi/sfx.py` dùng như nhạc thường và tự đặt mức.
5. **Soi shot giữ lâu.** `remotion holds` đo trên bản dựng; master báo nhịp đoạn mở và phần sau.

Render, fix, master giữ nguyên lệnh.

## Technical Context

**Language/Version**: Python 3 (Python của `bin/studio`, có numpy và Pillow như `wi/`)
**Primary Dependencies**: không thêm. Dùng lại `wi/voice.py`, `wi/sfx.py`, `wi/board.py` (chạy nguyên), `wi/wi.py` (`api`, `decode`, `write_wav`, `loudness`, `clip_path` khi chạy trên sân khấu), ffmpeg.
**Storage**: `episode.json` thêm `chapters`, `script[].chapter`, `sound.moods`; `films/<phim>/chapters/<Cxx>/{episode,public,out}` (cache giọng từng chương, ngoài `episode/` để không đổi `film_hash`); `episode/chapters.json`.
**Testing**: `tests/remotion/run.sh` + `tests/filmcheck/run.sh` (unittest, không mạng, không tốn tiền) và hai bộ chung.
**Target Platform**: WSL2/Linux, macOS.
**Project Type**: CLI nội bộ + skill.
**Performance Goals**:
- Ghép giọng 20 chương < 10 s khi đã cache.
- `holds` trên tập 10 phút < 2 phút.
- `selfcheck` < 1 s.

**Constraints**:
- Không sửa `tools/remotion/wi/` và `kit/`.
- Tiền chỉ tốn khi có `--yes` (giọng) hoặc `STUDIO_RM_PAID=1` (tiếng, nhạc).
- GPU bắt buộc.
- Không đưa Sonniss vào AI. Luồng này không dùng Sonniss.

**Scale/Scope**: tập 7–10 phút, 10–20 chương, 150–200 shot, 8–9 nghìn ký tự. Sửa khoảng 8 tệp, thêm 2 tệp code và 1 tệp test.

## Constitution Check

| Nguyên tắc | Đánh giá |
|---|---|
| I. Spec là nguồn sự thật | ✓ spec 049, câu làm rõ về nhạc đã ghi |
| II. Không đoán | ✓ một phim nhiều chương, nhạc ElevenLabs theo tâm trạng, nhánh: người dùng chốt; ngưỡng nhịp lấy từ `look.md` |
| III. MVP trước | ✓ US1–US3 (P1) đủ để làm một tập dài; US4–US6 thêm sau trong cùng nhánh |
| IV. Đo được | ✓ luật nhịp, ghép giọng, chặn theo chương, nhạc không lặp có test; `holds` đo trên khung |
| V. Đơn giản | ✓ một mô-đun mới; chương là trường thêm trong `episode.json`; nhạc đi qua đường clip sẵn có của `sfx.py` |
| VI. Thư viện gốc giữ nguyên | ✓ không đụng `lib/`, `wi/` |
| VII. Ba bộ máy | ✓ chỉ phim Remotion |
| VIII. Học bằng đo | ✓ ngưỡng nhịp 27/13 cắt/phút, 90 s, 12 s từ bảng đo của template |
| IX. Spec-kit cho phần mềm | ✓ công cụ đi spec; phim thử đi luồng làm phim |
| Bản quyền | ✓ nhạc và tiếng do ElevenLabs sinh vào thư viện ngoài git như tập ngắn; không dùng Sonniss |

Không vi phạm. Kiểm lại sau thiết kế: không đổi.

## Project Structure

### Documentation (this feature)

```text
specs/049-wi-long-episode/
├── spec.md · plan.md · research.md · data-model.md · quickstart.md
├── contracts/cli.md
├── checklists/requirements.md
└── tasks.md            (bước /speckit-tasks)
```

### Source Code

```text
tools/remotion/
├── longep.py          MỚI: chương, giọng theo chương, ghép, nhạc theo tâm trạng, holds, báo cáo dài
├── cli.py             sửa: wi voice/stills/board/sfx đi qua longep khi có chapters; lệnh holds; selfcheck --chapter; master báo nhịp dài
├── stage.py           sửa: liên kết tập con của từng chương (.rm/src/episodes/<slug>--c01 …)
├── selfcheck.py       sửa: tóm theo chương (đọc chapters.json + timeline)
└── CLAUDE.md          sửa: mục tập dài
tools/filmcheck/
├── rhythm.py          sửa: WHATIF_LONG, giới hạn shot và cắt/phút theo đoạn (mở/sau)
└── stylerefs.py       sửa: phim What If > 60 s lấy WHATIF_LONG
tests/remotion/test_longep.py      MỚI
tests/filmcheck/test_rhythm.py     sửa
.claude/skills/film-make/SKILL.md  sửa: mục tập What If dài
```

**Structure Decision**: mọi hành vi mới nằm trong `longep.py`, `cli.py` chỉ chuyển hướng. Các bước `wi/` vẫn chạy nguyên trên sân khấu, với tập con (chương) hoặc với tập chính.

## Complexity Tracking

Không có vi phạm cần biện minh.
