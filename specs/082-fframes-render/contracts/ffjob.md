# Contract: the drawing program `studio-ff.exe` (082)

`studio-ff.exe probe` → one JSON line `{"gpu": "NVIDIA GeForce RTX 5060", "type": "discrete", "vulkan": "1.4.341"}`;
exit 3 when no device or the first device is CPU/virtual.

`studio-ff.exe run <job.json>` reads:

```json
{"width": 1920, "height": 1080, "fps": 30, "frames": "C:\\…\\ff\\jobs\\coin-flip\\p0021\\svg",
 "fonts": "C:\\…\\ff\\fonts", "crf": 16, "preset": "medium", "scale": 1,
 "clips": [{"name": "S120", "from": 6400, "to": 6489, "out": "C:\\…\\p0021\\S120.mp4"},
           {"name": "S121", "from": 6490, "to": 6699, "out": "C:\\…\\p0021\\S121.mp4"}],
 "still": null}
```

- Frame `n` is read from `<frames>\f<n:06>.svg.gz`; a missing or unparsable frame fails the job with its number.
- Each clip is H.264 yuv420p bt709, `to - from + 1` frames, starting on a key frame.
- `"still": {"frame": 6500, "out": "…png"}` (instead of clips) writes one PNG (for `ffcompare`).

Writes JSON lines to stdout: `{"gpu": …}` first, `{"done": "<out>", "frames": n, "seconds": s}` per clip, last
`{"ok": true}`; on error `{"error": "<message>", "frame": n}` and exit 1 (3 for no GPU). Progress and logs go to stderr.
