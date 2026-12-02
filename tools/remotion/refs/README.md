# tools/remotion/refs/: tri thức của skill What If (specs/048)

Năm tệp chép nguyên từ skill `what-if-animation` (wi-skill, MIT License, Copyright (c) 2026 FreshStack; toàn văn ở
`tools/remotion/LICENSE-wi`). Không sửa nội dung; bài học riêng của xưởng ghi ở `tools/remotion/CLAUDE.md` hoặc
`channels/`.

| Tệp | Đọc ở bước |
|---|---|
| `formula.md` | 1 Script: công thức 7 nhịp, dáng 15–25 s, luật câu, chọn đề, phần kịch bản của `episode.json` |
| `look.md` | 3 Shot list (nhịp, từ vựng shot), 5 Self-check (11 điểm), 6 Animate (kiểm chuyển động) |
| `kit.md` | 4 Storyboard: bộ dựng, dàn nhân vật, bối cảnh, room kit, ánh sáng, UI |
| `sound.md` | 7 Sound: sự kiện tiếng, prompt, mức, chi phí |
| `traps.md` | Mọi bước: lỗi đã gặp, đọc trước khi tự nghĩ cách sửa |

## Đường dẫn: template → xưởng

| Template | Xưởng |
|---|---|
| `python <skill>/scripts/<bước>.py <slug>` | `sh bin/studio remotion wi <phim> <bước>` |
| `node <skill>/scripts/stills.mjs <slug> S3` | `sh bin/studio remotion wi <phim> stills S3` |
| `npx tsc --noEmit` + stills giữa shot | `sh bin/studio remotion build <phim>` |
| `src/engine/` | `tools/remotion/kit/` (không sửa trong việc phim; bản riêng ở `episode/parts.tsx`) |
| `src/episodes/<slug>/` | `films/<phim>/episode/` |
| `public/<slug>/` | `films/<phim>/public/` |
| `out/<slug>/` | `films/<phim>/out/` |
| `library/sfx/` | `$STUDIO_DATA/remotion/sfx` |
| Bảng tự soi ghi bằng tay | `sh bin/studio remotion selfcheck <phim>` (`films/<phim>/selfcheck.json`) |
