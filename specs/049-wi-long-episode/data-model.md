# Data model: 049

## episode.json (tập chính, thêm)
```json
{
 "chapters": [{"id": "C01", "beat": 1, "title": "Mở giữa hành động", "mood": "curious"}],
 "script": [{"chapter": "C01", "beat": "1 cold open", "text": "…"}],
 "gaps": {"chapter": 0.45, "...": "như 048"},
 "sound": {"moods": {"fun": ["prompt", 90], "curious": ["prompt", 90], "dark": ["prompt", 120], "climax": ["prompt", 60]},
           "music": {"from": "S1", "clip": "(longep ghi: bed_<slug>)"}, "clips": {}, "events": []}
}
```
- `chapters[].id`: `C` + 2 số, duy nhất, theo thứ tự. `beat`: 1–7, không giảm. Thiếu `mood` thì dùng `fun` cho nhịp 1–3, `dark` cho nhịp 4–6, `climax` cho nhịp 7.
- Mỗi `script[]` có `chapter` trỏ tới một chương có thật; các khối của một chương liền nhau.
- Tập dài khi có `chapters`. Luật nhịp dài áp theo độ dài > 60 s (R5).

## films/<phim>/chapters/<cid>/ (do longep tạo, ngoài git)
- `episode/episode.json`: `{id, script: [khối của chương], voice, gaps}`.
- `public/voice_raw.mp3`, `public/voice.wav`; `episode/words.json`; `out/words_raw.json`, `out/words_raw.orig.json`, `out/voice_meta.json` (của `voice.py`), `out/onset.json` (`{sig}`).

## episode/chapters.json (do longep ghi khi ghép)
`[{"id": "C01", "beat": 1, "title": "…", "mood": "curious", "s": 0.0, "e": 41.2}]`, tính bằng giây trên giọng đã ghép.

## out/costs-long.json
`[{"at": iso, "step": "voice|music|sound", "chapter": "C03", "chars": 812, "seconds": 0}]`

## selfcheck.json
Không đổi định dạng (048). Trạng thái chương được tính lúc đọc.
