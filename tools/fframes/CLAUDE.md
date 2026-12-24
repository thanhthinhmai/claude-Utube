# tools/fframes/: đường dựng nhanh của phim Remotion (specs/082)

Phim Remotion có `film.json → "renderer": "fframes"` thì phần hình không qua Chrome. Node vẽ mỗi khung thành SVG (`tools/remotion/svg/`), `studio-ff.exe` (crate này, fframes 1.5.0, MIT) vẽ SVG bằng Skia Vulkan trên GPU rồi mã hoá H.264 (bt709). Ảnh tĩnh, Board, Design, dữ liệu máy quay và tiếng do code của phim phát vẫn qua Remotion. Phim không có `renderer` thì y hệt trước.

## Vì sao chạy bên Windows
- Trong WSL chỉ có Vulkan phần mềm (lavapipe). Driver Vulkan của NVIDIA chỉ có bên Windows, nên `studio-ff.exe` chạy bên Windows và WSL gọi nó qua `cmd.exe`, giống After Effects (research R1).
- Mọi thứ nằm trong `<win_dir>` (mặc định `%LOCALAPPDATA%\claude-utube\ff`): `bin\` (exe + DLL FFmpeg), `src\` (bản chép để build), `fonts\` (TTF của kit), `jobs\<phim>\<phần>\` (SVG tạm, xoá sau mỗi phần), `lock` (mỗi lúc một việc dựng nhanh).

## Bản kèm app Windows (specs/083)
- Mã hoá bằng NVENC (`h264_nvenc`, `preset p5, tune hq, rc vbr, cq 19`): bản FFmpeg LGPL không có libx264. Job JSON có `encoder` (`nvenc` mặc định, `x264` cho bản tự build với FFmpeg GPL). `studio-ff encoders` in bộ mã hoá FFmpeg có (không cần GPU).
- CI (`fframes.yml`, và job `fframes-win` của `desktop-release.yml`) chạy `ci-build.sh`: FFmpeg theo `bundle.lock` (kiểm SHA-256), `cargo build`, ra `dist/ff/win/` gồm exe, DLL, giấy phép, `ff-manifest.json`; `credits-check.py --ff` chặn phần GPL. Bộ cài chép vào `resources/ff`; app (`desktop/ffbundle.js`) chép sang `<win_dir>\bundle\<bản>\`, ghi `bundle.json` sau cùng, dọn bản cũ khi không bị dùng.
- Thứ tự chương trình (`ff.programs()`): `fframes config --bin` của chủ xưởng → `bundle.json` → `<win_dir>\bin` (bản `fframes build`); dùng cái đầu tiên build từ cùng nguồn (`src_hash`, bỏ `\r`). `fframes build` từ chối khi đang có việc dựng giữ khoá (Windows không thay được `.exe` đang chạy).
- `ff.default()` cho phim mới: xưởng nhóm (`STUDIO_MODE=online` mà `RUNNER` khác `local`) hay máy không phải WSL thì Remotion, không kiểm; app desktop chạy `STUDIO_MODE=online` với `RUNNER=local` nên vẫn kiểm. `ff.peek()` cho trang `/me` (không chờ GPU, làm mới ở nền).

## Lệnh
- `sh bin/studio fframes status [--json]`: từng phần (windows, program, ffmpeg, fonts, gpu, và công cụ build khi không có chương trình dùng được); mã 0 dùng được, 3 không có GPU, 4 thiếu phần; ghi lại kết quả kiểm cho phim mới.
- `fframes config --ffmpeg '<thư mục FFmpeg 9.0.2 shared>' [--libclang …] [--win-dir …]` → `.studio/fframes.json` (không vào git).
- `fframes build`: chép nguồn sang `<win_dir>\src`, `cargo build --release` bên Windows, chép exe + DLL vào `bin\`, ghi `built.src_hash`. Sửa `src/*.rs`, `Cargo.toml` hay `Cargo.lock` thì `status` báo "built from older sources".
- `fframes fonts`: tải TTF (OFL) của Bricolage Grotesque 600/700/800, Fragment Mono 400, Kalam 400/700 từ Google Fonts.
- Xưởng không cài gì. Muốn tự build thì chủ xưởng tự cài: Rust (`winget install Rustlang.Rustup`), VS 2022 Build Tools (C++), LLVM (`winget install LLVM.LLVM`), FFmpeg 9.0.2 shared của BtbN.

## Bẫy
- FFmpeg 9.1 không build được (bindgen không biết `CUarray`): dùng bản 9.0.2.
- Lúc build, DLL của FFmpeg phải nằm trên PATH, vì proc-macro của fframes nạp chúng (lỗi "can't find crate for fframes_media_dir_macro").
- `cmd.exe` không nhận thư mục làm việc trong WSL (chạy từ `/mnt/c`), và dấu nháy viết sẵn trong một đối số bị WSL thoát lại: truyền lệnh thành từng đối số (`ff._cmd([...])`), biến môi trường qua `WSLENV`.
- fframes mặc định ma trận màu Bt601: phải đặt `YuvMatrix::Bt709`. Log của fframes làm bẩn stdout: logger `Silent`.
- Clip ngắn chậm (1 khung 0,35 s, 30 khung 6,1 s, 300 khung 18,8 s): mỗi việc video một clip, không ép khung khoá giữa clip. Lần `fix` đầu tiên trên video của đường nhanh đi đường mã hoá lại của `splice.py`.
- `feDropShadow` cần `color-interpolation-filters="sRGB"` (`tosvg.mjs` tự thêm), không thì bóng thành quầng sáng.
- Phông lạ (vd. `Fredoka` mà phim không nạp) và họ chung `sans-serif`/`serif`/`monospace`: Chrome vẽ bằng phông fontconfig trả về (DejaVu trên WSL), còn kho phông của fframes tra họ chung ra "Arial"/"Times New Roman"/"Courier New" và **bỏ chữ** khi không có. `fframes fonts` chép DejaVu Sans/Serif/Mono (thường + đậm) của máy, đổi tên họ thành ba tên đó (`ff.rename_font`, không cần thư viện phông). Đừng bỏ các tệp `fallback-*.ttf`: thiếu là chữ biến mất (coin-flip: áp phích "FRIDAY").
- Lớp hạt nhiễu (`feTurbulence`, vd. `epGrain`) mỗi bộ vẽ sinh khác nhau: SSIM từng khung với Remotion chỉ ~0,96 dù hình giống; so sau khi làm mờ 2 px (`gblur=2`) thì ~0,994. So phải dùng cùng một bản code: master cũ dựng từ code cũ lệch cả máy quay.
- HTML ngoài `<div>`/`<svg>` (`<img>`, `<span>`, chữ trong div, `foreignObject`, CSS lạ) làm phần đó dừng và nêu tên shot: vẽ bằng SVG, hoặc bỏ `renderer` để dựng bằng Remotion.

## Test
`tests/remotion/test_ffpath.py` (đường dựng với `studio-ff` giả `STUDIO_FF_FAKE` và khung giả `STUDIO_FF_FRAMES_FAKE`, `tests/remotion/fffake.py`), `test_ffconfig.py` (`fframes status`), `test_ffsvg.py` (bộ đổi SVG). Chạy trong `sh tests/remotion/run.sh`.
