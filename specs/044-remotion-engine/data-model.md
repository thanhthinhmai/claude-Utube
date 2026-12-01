# Data Model: 044 Remotion engine

## Phim Remotion (`films/<tên>/`)

Tệp tập nằm trong `episode/`, không ở gốc phim: `.rm/src/episodes/<slug>` trỏ vào `episode/`, nên không có liên kết nào trỏ ngược vào chính `.rm/` (tránh vòng lặp khi kiểm kiểu và bundle).

| Tệp | Ghi bởi | Nội dung |
|---|---|---|
| `film.json` | `remotion new` | `{"engine":"remotion","slug":"snowed-in","fps":30,"kit":"<băm kit lúc dựng gần nhất>"}` |
| `episode/episode.json` | người viết / `wi.py` | như wi-studio: `id`, `slug`, `title`, `voice`, `gaps`… |
| `episode/timeline.json` | `plan.py` | `{slug, title, fps, total, segments:[{shot, a, b, t0, t1, line}]}` |
| `episode/index.tsx`, `shots.tsx`, `parts.tsx` | người viết | tập; import `'../../engine'` |
| `episode/words.json` | `voice.py` | mốc từ |
| `public/` | `voice.py`, `sfx.py` | `voice.wav`, `music.wav`, `sfx.wav`, `take/` |
| `out/<slug>-raw.mp4` | `render` / `fix` | hình; có khoá khung ở đầu mỗi shot |
| `out/<slug>-final.mp4` | `master.py` | bản có tiếng; tệp mới mỗi lần (R6) |
| `out/.prev/` | `fix` / `render` | đúng một bản raw trước |
| `out/.stills/<S>.png` | `build` | ảnh giữa mỗi shot |
| `out/shots.json` | `qc` / `shots export` | `[[t0, t1, set, S]]` theo giây |
| `out/build.json` | `render` / `fix` / `build` | bản ghi dựng (dưới đây) |
| `.rm/` | `stage.py` | sân khấu liên kết; không vào git, có thể xoá |

### Luật kiểm
- `film.json.engine == "remotion"`; `slug` khớp `timeline.slug` và `episode.slug`.
- `timeline.segments`:
  - liền nhau: `a[0] = 0`, `b[i] = a[i+1]`, `b[-1] = total`;
  - mã shot duy nhất;
  - mỗi mã có export trong `shots.tsx` (`build` kiểm qua kiểu TS).
- `fix`:
  - mọi shot nêu tên phải có trong `segments`;
  - số khung của raw hiện có phải bằng `total`, không thì từ chối (mã 2, gợi ý `render`).

## Bản ghi dựng (`out/build.json`)

```json
{"kind":"render|fix|build","at":"…","kit_hash":"…","film_hash":"…","total":3600,
 "shots":["S20","S25"],"renderer":"gpu|software","frames_ok":true,"prev":"out/.prev/snowed-in-raw.mp4"}
```

- `status` so `kit_hash` và `film_hash` với hiện tại để báo "cũ".
- `film_hash` băm `shots.tsx`, `index.tsx`, `parts.tsx`, `timeline.json`.

## Bộ đếm lượt dựng (`$STUDIO_DATA/remotion/renders-YYYY-MM.json`)

```json
{"month":"2026-12","rows":[{"at":"…","job":"j-…","film":"…","kind":"render|fix","frames":3600,"where":"online|local"}]}
```

Chỉ thêm dòng, không chặn việc.

## Trạng thái phim

```text
new → (voice) → planned(timeline) → built(stills) → [Shots duyệt] → rendered(raw) → mixed(final) → delivered(film replace)
rendered --fix S…--> rendered (raw mới, .prev = raw cũ)
mixed: master ghi tệp mới; delivered chỉ đổi qua film replace
```
