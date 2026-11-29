# Data model (042)

- `set.json → max_seconds`: number (30–1800) or 0 = whole. `videos[].segments` = [[0, duration]] when whole.
- `profile/<v>/shots.json → shots[]` adds:
  - `strip`: "shot-strips/S012.jpg", `strip_t`: [t…]
  - `labels`: {"a": {...v4}, "b": {...v4}, "agree": bool}; top-level `scale` = agreed start scale,
    `scale_end`, `angle`, `lens`, `framing`, `lighting`, `composition`, `depth`, `layers` (agreed or pass A when
    agree; absent when not agreed)
  - `depth_m`: {"layers": int, "spread": float, "fg": float, "thirds": float, "headroom": float, "frames": 3}
  - `palette`: [[L, a, b, share]×5], `key`: {"p5","p50","p95","contrast","warm"}
  - `cut_src`: "both" | "ffmpeg" | "transnet" | "user"
- `profile/label-review.json`: [{"ref": "v03:S041", "a": {...}, "b": {...}, "strip": "..."}]
- `profile/<v>/cut-review.json`: [{"t": 123.4, "by": "transnet", "frames": "...", "decision": null}]
- `profile/beats.json` (existing format) + per beat `kind`, `shots`, `wpm`, `pauses`, `cuts_per_min`.
- Style `shots.json → depth.measured`: {"version": 1, "by_size": {"wide": {"n": 412, "layers": [2,3,3],
  "spread": [..], "fg": [..], "evidence": ["v03:S041", ...]}}}
- Style `color.json` (new): {"palette": [...], "by_part": [{"part": "hook", "warm": .., "p50": ..}], "evidence": [...]}
