# Tasks: 049 Tập What If dài, một phim nhiều chương

## Phase 1: Setup
- [X] T001 Tạo khung `tools/remotion/longep.py` (đọc `chapters`, kiểm hợp lệ theo data-model: id `C`+2 số duy nhất, `beat` 1–7 không giảm, mỗi `script[].chapter` có thật và liền nhau; `is_long(doc)`), và `tests/remotion/test_longep.py` rỗng chạy được trong `tests/remotion/run.sh`

## Phase 2: Foundational
- [X] T002 `tools/remotion/stage.py`: hàm `link_chapter(film, slug, cid)` liên kết `.rm/src/episodes/<slug>--<cid>`, `public/<slug>--<cid>`, `out/<slug>--<cid>` vào `films/<phim>/chapters/<cid>/{episode,public,out}`; `build()` gỡ liên kết chương cũ không còn dùng
- [X] T003 `longep.chapter_ranges(doc)`: đọc `episode/chapters.json` + `timeline.json`, trả chương → khoảng giây và chương → danh sách shot (shot thuộc chương chứa điểm bắt đầu đoạn đầu tiên của nó)

## Phase 3: US2 – giọng theo chương (P1)
- [X] T004 [US2] Test trong `tests/remotion/test_longep.py`: ước tính chỉ đếm chương có dấu đổi (dấu như `wi/voice.py`: sha1 `[text, V]`); chương > 4.500 ký tự tách tại câu; ghép 3 chương giả (wav + words.json) cho mốc từ tăng dần, độ dài = tổng + khoảng nghỉ, `chapters.json` đúng; sửa mốc đầu câu dời từ đầu câu tới năng lượng và không sửa lần hai
- [X] T005 [US2] `longep.voice_plan(doc)` (ghi `chapters/<cid>/episode/episode.json`, trả số ký tự cần đọc mỗi chương), `split_long()`
- [X] T006 [US2] `longep.fix_onsets(chapter_dir)` (R3) và `longep.join(doc)` (R4: `public/voice.wav`, `episode/words.json`, `episode/chapters.json`, fade 4 ms, `gaps.chapter` 0,45 s)
- [X] T007 [US2] `tools/remotion/cli.py`: `wi voice` của tập dài → `longep.voice(doc, yes, only)`: in ước tính, mã 1 khi thiếu `--yes`; với `--yes` chạy `wi/voice.py <slug>--<cid>` cho từng chương thiếu, sửa mốc, chạy lại `voice.py` (cache) để siết, ghép; ghi `out/costs-long.json`; API lỗi → mã 3, giữ chương đã đọc

## Phase 4: US3 – nhịp phim dài (P1)
- [X] T008 [US3] Test trong `tests/filmcheck/test_rhythm.py`: tập 10 phút đoạn mở nhanh + phần sau shot 8–12 s đạt; đoạn mở chậm (< 27/phút) không đạt; shot 13 s không đạt; shot 4 s trong 90 s đầu không đạt; phim What If 26 s vẫn dùng `WHATIF`
- [X] T009 [US3] `tools/filmcheck/rhythm.py`: `WHATIF_LONG` (R5), `measure()` dùng `open_s`/`open_shot_max` cho giới hạn shot theo thời điểm và thêm luật `pace_open`/`pace_rest` (cắt/phút từng đoạn, bỏ qua đoạn < 30 s); thông báo có giới hạn
- [X] T010 [US3] `tools/filmcheck/stylerefs.py`: phim What If dài > 60 s lấy `WHATIF_LONG`, còn lại `WHATIF`

## Phase 5: US1 – luồng tập dài (P1)
- [X] T011 [US1] `cli.py` master của tập dài: in và ghi `out/report-long.json` (độ dài, cắt/phút mở và sau, chương, shot, ký tự giọng, giây nhạc) (R9)
- [X] T012 [US1] `.claude/skills/film-make/SKILL.md`: mục "Tập What If dài (specs/049)": khi nào (> 60 s), chia chương theo 7 nhịp (chương nhịp 4 có số liệu thật), thứ tự làm theo chương, hai chỗ hỏi credit (giọng theo chương, nhạc + tiếng), làm qua nhiều phiên với HANDOFF.md

## Phase 6: US4 – storyboard và tự soi theo chương (P2)
- [X] T013 [US4] Test: `selfcheck` tóm theo chương; `--pass C02` đặt đạt mọi shot của C02; render bị chặn nêu chương
- [X] T014 [US4] `tools/remotion/selfcheck.py` + `cli.py`: dòng tóm theo chương, `--chapter`, `--pass Cxx`; thông báo chặn nêu chương
- [X] T015 [US4] `cli.py` `wi stills --chapter` (lọc shot cho `_stills`) và `wi board [--chapter]` của tập dài → `longep.board(doc, cid)` (Pillow, `out/board-Cxx.jpg`)

## Phase 7: US5 – nhạc theo tâm trạng (P2)
- [X] T016 [US5] Test: `longep.bed()` từ 3 đoạn giả cho chương 30–60 s: đúng tâm trạng mỗi chương, không đoạn nào lặp nguyên văn quá 2 lần liền, chỗ đổi có crossfade; dấu bed đổi khi kế hoạch đổi
- [X] T017 [US5] `longep.music(doc, dry, paid)`: liệt kê, mã 1 khi cần sinh mà không có `STUDIO_RM_PAID=1`, sinh qua `/v1/music` (lỗi quyền → mã 3 kèm đề xuất), dựng bed vào thư viện, ghi `sound.music.clip` và `sound.clips[bed]`; `cli.py` `wi music`, `wi sfx` của tập dài chạy `music` trước

## Phase 8: US6 – shot giữ lâu và sửa theo shot (P2)
- [X] T018 [US6] Test: `longep.still_windows()` trên chuỗi chênh lệch giả báo cửa sổ 3 s đứng yên, không báo khi có chuyển động
- [X] T019 [US6] `cli.py` lệnh `holds <phim>` (R7)
- [X] T020 [US6] Kiểm `remotion fix <phim> S40,S41` trên tập dài chỉ dựng lại các shot đó (test có sẵn của `fix`; thêm một test với timeline > 60 s nếu chưa có)

## Phase 9: Polish
- [X] T021 [P] `tools/remotion/CLAUDE.md` (mục tập dài, lệnh mới, bẫy) và một dòng trong `CLAUDE.md` gốc mục Phim Remotion
- [X] T022 Chạy `sh tests/remotion/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/run.sh`; đối chiếu FR/SC
