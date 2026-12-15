# Data model: 067

## captions.json (`references/<set>/profile/<v>/captions.json`)
```json
{"source": "uploader|automatic|none", "lang": "en", "sentences": [{"text": "…", "start": 12.31, "end": 15.02, "aligned": true}],
 "markers": [{"kind": "music", "t": 128.5}], "made": "2026-12-15T…"}
```
- `kind`: lowercase text inside the brackets (`music`, `crying`, `laughter`, `screaming`, `snorts`, `applause`…).

## lines.json (`references/<set>/profile/<v>/lines.json`)
```json
{"S028": {"t0": 73.03, "t1": 75.97, "said": ["…"], "also": ["…"], "markers": [{"kind": "music", "t": 74.0}]}}
```

## episode.json additions (film)
```json
"follow": {"set": "ifnation-reborn", "shots": {"S1": {"ref": "v01:S028"}},
           "override": {"S13": {"px": -1177.3, "py": -82.4, "why": "tracker locked on the fish; picture pans right"}}},
"keys": {"S4": [{"word": "hand", "n": 1, "frame": 9, "what": "stack up"}]}
```
- `ref`: `<video id>:<reference shot id>`; a shot without an entry is an own shot.
- `override` keys: any of `move, zoom_pct, ease, px, py`; `why` required (non-empty).
- `keys[].frame`: key-pose frame inside the shot (0-based); `n` default 1.

## shot-words.json (`films/<f>/episode/shot-words.json`)
`{"S4": [{"w": "hand", "n": 1, "f": 8}, …]}` — frame of the word start inside the shot.

## compare.json (`films/<f>/out/compare.json`)
`{"shots": [{"id": "S1", "ref": "v01:S028", "ref_m": {…}, "film_m": {…}, "d": {"zoom": 0.4, "ease": [..], "drift_sign": true}, "ok": true, "why": []}], "summary": {"move": "23/23", "zoom_p50": 0.46, "ease_p50": 0.023}}`

## sound-suggest.json (`films/<f>/out/sound-suggest.json`)
`{"S1": {"setting": "street", "seconds": 67.0, "sure": {"coins dropping": 1}, "likely": {…}, "per_min": 5.4, "quiet": [..], "markers": ["music"], "library": {"coins dropping": "coin"}, "to_make": ["car horn"]}}`

## .sync.json (app store film copy)
`{"at": "…", "by": "push|pull", "files": {"episode/set_wedding.tsx": "<md5>", "shot-notes.json": "<md5>", "ifn-follow.mp4": "<md5>"}}`
