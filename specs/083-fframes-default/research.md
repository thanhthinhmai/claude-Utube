# Research: 083 fframes as the default renderer

## R1. Encoder: NVENC through fframes
- Decision: `studio-ff` asks fframes for `preferred_encoder: "h264_nvenc"` with fixed params
  `preset=p5, tune=hq, rc=vbr, cq=19, b=0, profile=high, bf=2, spatial-aq=1, g=<fps*2>`, pixel format `yuv420p`,
  BT.709 tags as today. The job JSON keeps `crf`/`preset` fields for the hand build but the encoder is the job's new
  `encoder` field (default `nvenc`; `x264` allowed only when the loaded FFmpeg has libx264, for spec 082 hand builds).
- Rationale: fframes 1.5.0 knows hardware encoders (`frame_export.rs`: "The encoder runs on dedicated hardware, e.g.
  `h264_nvenc`"), opens any libav encoder by name (`stream::find_encoder`) and passes `codec_params` as encoder options
  (unknown ones are only warned). NVENC is in BtbN's LGPL builds (nv-codec-headers, MIT); the path is already NVIDIA
  only. Encoding moves off the CPU, so the draw stage should get faster, not slower.
- Splicing (spec 082 SC-005): each clip is a new encoder, so it starts on an IDR frame; `splice.py` copies when the
  stream parameters match, and every part of a film uses the same params. The SAR tag fix (`_tag_sar`) stays.
- Risk: frames drawn with x264 and with NVENC differ in stream params → `splice.py` would re-encode. So the render
  record gets `encoder` and `reuse_plan` redraws all when it differs (as "drawn by the other path").
- To verify in the first task (live): 300 frames of coin-flip-ff with NVENC: SSIM vs Remotion ≥ 0.97/0.98, file size
  within ±30 % of x264 crf 16, a part spliced with `exact: True`.
- Alternatives: OpenH264 (BSD; lower quality, CPU), libx264 with a GPL build (source-offer duties): rejected by the
  owner (Q1 → A).

## R2. The FFmpeg build to ship
- Decision: BtbN `ffmpeg-n9.0-latest-win64-lgpl-shared-9.0` pinned by file name and SHA-256 in
  `tools/fframes/bundle.lock` (url, sha256, version). Only the DLLs fframes loads are shipped (avcodec, avformat,
  avutil, swscale, swresample, avfilter, avdevice as linked) plus `LICENSE.txt` of the build.
- Rationale: 082 found 9.1 fails (CUarray) and 9.0.2 works; the LGPL variant of the same branch has the same ABI.
  LGPL allows shipping the DLLs unmodified with the notice; users can swap DLLs (dynamic linking), which the shared
  build gives.
- Alternatives: building FFmpeg ourselves (hours of CI, no gain).

## R3. Where the bundled program lives and how the core finds it
- Decision: the Windows installer carries `resources/ff/` (studio-ff.exe, DLLs, licences, `ff-manifest.json` with
  version, src hash, encoder, ffmpeg name, sha256 per file). On start (and after an update) the app copies it to
  `%LOCALAPPDATA%\claude-utube\ff\bundle\<version>\` if absent, then writes `%LOCALAPPDATA%\claude-utube\ff\bundle.json`
  `{version, dir, src_hash}` atomically. Old `bundle\<v>` folders are removed only when `<win_dir>\lock` is free.
- `ff.py` program order: config `bin` set by the owner (hand build) → `bundle.json` → `<win_dir>\bin` (spec 082
  default). `fframes status` prints `program: bundled 0.4.0` or `program: hand-built (<path>)`.
- Rationale: a versioned folder means an update never overwrites a file in use (FR-008) without making the app wait.
  The core (WSL) reads Windows files through `/mnt/c`, as 082 does.
- Alternatives: copying into `<win_dir>\bin` (would overwrite during a render); running from the install folder
  (Program Files path may change with the install dir; updates replace it in place).

## R4. Building studio-ff in the release pipeline
- Decision: new job `fframes-win` on `windows-latest` in `desktop-release.yml` (and `desktop.yml` checks it on push
  only when `tools/fframes/**` changes): Rust stable (preinstalled), LLVM (preinstalled `C:\Program Files\LLVM`,
  `LIBCLANG_PATH`), FFmpeg from `bundle.lock` (checked SHA-256), `cargo build --release`; output `dist/ff/win/`.
  Cached with `actions/cache` keyed by `hashFiles('tools/fframes/Cargo.lock','tools/fframes/src/**','tools/fframes/bundle.lock')`
  so an unchanged crate costs only the restore. The installers job restores it (`fail-on-cache-miss`), and
  `electron-builder.yml` → `win.extraResources` adds `from: ../dist/ff/win, to: ff`.
- Rationale: the owner's machine never builds; a release with no crate change adds about 1 minute.
- Risk: Windows minutes count ×2; the first build ~10–15 min. Accepted.

## R5. The default at film creation
- Decision: `film.default_renderer()` returns `("fframes", None)` or `("remotion", "<part>: <fix>")` from
  `ff.status(probe_gpu=True)`, cached in `.studio/fframes-check.json` for 10 minutes (the GPU probe takes ~2–4 s).
  A team server (`STUDIO_MODE=online` with `RUNNER` other than `local`) and non-WSL machines return Remotion without probing. Found while building: the desktop app's host also runs `STUDIO_MODE=online`, with `RUNNER=local`, so it is checked like the command line. `remotion new` writes it
  unless `--renderer remotion|fframes` is given; `--renderer fframes` on a machine that fails is refused (exit 4) with
  the reason.
- The app: `GET /api/v1/me` gains `fframes: {ready, gpu, message}` (like `ae`) from `ff.peek()` (the cached check; a stale one is refreshed in a background thread, so the page never waits for the GPU probe); New film → Remotion sends
  `renderer` in the job input; the agent's `remotion new` line gets `--renderer <x>` when the input has it.
- Templates: `templates.save` already writes only engine/fps/method; a test pins that `renderer` is not carried.

## R6. Switching on the film page
- Decision: op `renderer-set` in `tools/filmcheck/edit.py` (point-free, logged in `.check/edits.jsonl`) writes
  `film.json → renderer`; refused with the check's reason when switching to the fast path on a machine that fails.
  The page shows the current path, the last render's path/GPU/draw time from `out/build.json`, and the note "the next
  render draws the whole video again". No render starts.
- Approvals: Video approvals of parts carry over by the picture match of spec 076 (middle frame per shot), so a switch
  does not reset approved parts when the picture is the same.

## R7. Constitution
- 4.3.0, principle VII: new Remotion films default to the fast path where the machine can use it (Windows + WSL,
  NVIDIA GPU); the Windows app ships studio-ff and an LGPL FFmpeg; stills, Board, Design and code-played sound stay on
  Remotion; a film can be switched. Replaces "bộ công cụ build do người dùng tự cài" with "the app ships it; a hand
  build stays possible".
