# Data model: 048

## selfcheck.json (`films/<phim>/selfcheck.json`)

```json
{
  "schema": "wi-selfcheck/1",
  "common": "<băm parts.tsx + index.tsx>",
  "shots": {
    "S1": {
      "sig": "<dấu shot lúc soi>",
      "at": "2026-12-02T15:00:00",
      "by": "claude",
      "points": {"read": "pass", "sizes": "pass", "light": "fail", "pop": "pass", "depth": "pass", "full": "pass",
                 "perspective": "pass", "acting": "pass", "continuity": "pass", "text": "pass", "ours": "pass"},
      "notes": {"light": "không có nguồn sáng nhìn thấy"}
    }
  }
}
```

- 11 mã điểm cố định, theo thứ tự của `refs/look.md`: `read, sizes, light, pop, depth, full, perspective, acting, continuity, text, ours`.
- Giá trị: `"pass"`, `"fail"`, hoặc `null` (chưa soi). `fail` nên có `notes.<mã>`.
- Trạng thái một shot: **missing** (không có mục) · **stale** (`sig` ≠ dấu hiện tại) · **open** (còn `null`) · **fail** (có `fail`) · **pass**.
- `init` giữ nguyên mục có `sig` khớp; mục cũ hoặc thiếu được tạo lại với 11 điểm `null` và `sig` mới; xoá shot không còn trong timeline.

## film.json (thêm)
- `"method": "whatif"`: bật chốt chặn và luồng 8 bước.
- `"auto_review": false` (tuỳ chọn): tắt tự duyệt điểm cho phim này.
