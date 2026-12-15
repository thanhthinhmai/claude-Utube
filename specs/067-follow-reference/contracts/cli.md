# CLI contract: 067

| Command | Does | Exit |
|---|---|---|
| `sh bin/studio learn captions <set> [--videos v01] [--lang en] [--vtt FILE]` | fetch captions (or read FILE), write `captions.json` | 0 ok · 1 no captions (fallback noted) · 3 no words.json / no yt-dlp |
| `sh bin/studio learn lines <set> [--videos v01]` | `lines.json` per video | 0 · 3 missing shots/words |
| `sh bin/studio remotion follow <film> [--write]` | print the camera per shot; `--write` writes `episode/follow.tsx` | 0 · 1 a shot refused (no measurement, unreliable without override, override without why) · 2 no `follow` block |
| `sh bin/studio remotion compare <film> [--video F] [--shots S1,S2] [--json]` | measure film shots vs reference, `out/compare.json` | 0 all in tolerance · 1 some out |
| `sh bin/studio remotion strip <film> [--shots S1] [--n 5]` | `out/strips/S#.jpg` film above reference | 0 · 3 reference video missing |
| `sh bin/studio remotion sbs <film> [--out F]` | side-by-side mp4 | 0 · 3 reference video missing |
| `sh bin/studio remotion words <film>` | `episode/shot-words.json` + `.md` (also written by `wi plan`) | 0 · 2 no timeline/words |
| `sh bin/studio remotion sound-suggest <film> [--json]` | per shot learned sounds, density, markers, library match | 0 · 3 no sfx.json |
| `sh bin/studio qc plan <film>` | + rule `rm_key_word`, `rm_key_word_missing` | as before |
| `sh bin/studio film push <film> [--dir D] [--video F] [--shots F]` | guarded copy to the app store | 0 · 1 refused (app-side changes listed, pull command printed) · 4 checksum mismatch · 2 store not found |
| `sh bin/studio film pull <film> [--dir D]` | bring app-side changes into the project | 0 · 2 store not found |
