# Data model: fframes render path (082)

## film.json (per film, existing file)

| Field | Values | Default | Meaning |
|---|---|---|---|
| `renderer` | `"remotion"`, `"fframes"` | absent = `"remotion"` | how the film's **video** jobs are drawn (FR-001). Any other value: `RmError("bad")`. Only for `engine: "remotion"` films. |

## fframes config (per machine): `.studio/fframes.json` (not in git)

| Field | Example | Meaning |
|---|---|---|
| `win_dir` | `C:\Users\APC\AppData\Local\claude-utube\ff` | the Windows folder: `bin\` (binary, DLLs), `src\` (build copy), `fonts\`, `jobs\<film>\<part>\` (temporary), `lock` |
| `ffmpeg_dir` | `C:\Users\APC\fframes-test\ffmpeg-n9.0.2-39-g7adfbe40dc-win64-gpl-shared-9.0` | FFmpeg 9.0.x shared build (owner downloads) |
| `libclang` | `C:\Program Files\LLVM\bin` | for the build only |
| `cargo` | `%USERPROFILE%\.cargo\bin\cargo.exe` | for the build only |
| `built` | `{"version": "1.5.0", "src_hash": "…", "at": "…"}` | written by `fframes build`; a source change makes `status` say "rebuild" |

## Job file (WSL writes, drawing program reads): `<job dir>\job.json`

See [contracts/ffjob.md](contracts/ffjob.md). Entities: **job** (size, fps, frame folder, fonts folder, encoder
settings, clips), **clip** (name, first and last frame, output file).

## Frame picture

`f<NNNNNN>.svg.gz`: one standalone SVG 1.1 document per frame (`width`/`height`/`viewBox` = the film's size), made
by `svg/tosvg.mjs` from the composition's markup. Lifetime: one part; removed after the part's clips are written. Lives in `<win_dir>\jobs\<film>\<part>\svg\`.

## Lock: `<win_dir>\lock`

`{"film": "coin-flip-ff", "pid": 1234, "at": "…"}` while a fast-path job runs; a second job refuses (exit 1,
"a fast-path render is running (<film>)"); a lock whose WSL pid is gone is taken over.

## Render record: `films/<f>/out/build.json` (existing), new fields

| Field | Example | Meaning |
|---|---|---|
| `path` | `"fframes"` / `"remotion"` | which path drew the last render or fix (FR-011) |
| `gpu` | `"NVIDIA GeForce RTX 5060"` | the Vulkan device (fframes) or the ANGLE renderer string (Remotion) |
| `stages` | `{"svg": 4.9, "transfer": 1.9, "draw": 19.2, "sound": 3.1}` | seconds per stage, summed over parts |
| `renderer` | `"gpu"` | unchanged meaning; the fast path only ever writes `"gpu"` |

`reuse_plan()` (specs/050) also compares `path`: a raw video drawn by the other path is drawn again in full (looks
differ slightly between paths, so a mixed master is not allowed).

## Comparison report: `films/<f>/out/ffcompare/report.json`

`{"frames": [{"frame": 6500, "shot": "S120", "ssim": 0.981}], "min": 0.972, "median": 0.984, "bar": {"min": 0.97,
"median": 0.98}, "pass": true, "sheet": "sheet.jpg"}`; `sheet.jpg`: Remotion left, fframes right, one row per frame.
