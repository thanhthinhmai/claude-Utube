# tools/remotion/: bộ máy Remotion (specs/044)

Dạng thứ hai của bộ máy trang web (hiến pháp 4.1.0 nguyên tắc VII). Remotion chỉ lo hình; kịch bản, giọng, tiếng, gói đăng là các bước sẵn có.

## Phim
- `films/<tên>/film.json` → `{"engine": "remotion", "slug", "fps"}`; tệp tập ở `episode/` (không ở gốc phim, tránh vòng liên kết), `public/` giữ `voice.wav`, `music.wav`, `sfx.wav`.
- `out/<slug>-raw.mp4` (hình + tiếng, khoá khung ở đầu mỗi shot), `out/<slug>-final.mp4` (master, tệp mới mỗi lần), `out/.prev/` (một bản raw trước), `out/.stills/`, `out/shots.json`, `out/build.json` (`kit_hash`, `film_hash`, `shot_hashes`).
- `.rm/` là sân khấu liên kết do `stage.py` dựng lại mỗi lệnh (có thể xoá): `src/engine` → `kit/`, `src/episodes/<slug>` → `episode/`, `public/<slug>`, `out/<slug>`, `library` → `$STUDIO_DATA/remotion`, `node_modules`. Bundle chạy với `resolve.symlinks=false`, `tsc` với `preserveSymlinks`.

## Lệnh (`sh bin/studio remotion …`, mã thoát 0/1/2/3/4/5 như `contracts/cli.md`)
- `new <phim> [--from <wi-studio> --slug <slug>]` · `status [<phim>]` · `build <phim> [--shots] [--cpu]` · `render <phim> [--fresh] [--no-mix]` · `fix <phim> [S1,S2] [--no-mix]` · `uses <phim> <tên…>` · `wi <phim> <bước> …` · `frames <phim> <job.json>` (cho qc tầng 2).
- GPU bắt buộc (`probe`), trừ `config render software` hoặc việc online. Ảnh màu ra `yuv420p`/`bt709` để `fix` chép nguyên các shot không đổi.
- `wi … sfx` bỏ `ELEVENLABS_API_KEY` trừ khi `STUDIO_RM_PAID=1`; `wi … voice`: `voice.engine: "kokoro"` chạy `wi/take.py` (Kokoro + faster-whisper, Python của thư viện, miễn phí); mọi giọng khác là `wi/voice.py` (ElevenLabs) và cần `--yes`.

## Bẫy
- Không sửa `kit/` trong việc của khách; lỗi ở kit thì viết bản riêng trong `episode/parts.tsx`.
- Không sửa `wi/` (Q3: chép nguyên). Muốn đổi hành vi thì bọc ở `cli.py`.
- Thư viện tiếng (`$STUDIO_DATA/remotion/sfx`) do ElevenLabs sinh: không vào git, không vào bộ cài (research R9).
- Bộ cài: `npm ci --omit=dev` (~426 MB), giữ `@remotion/studio` vì bundler cần.
