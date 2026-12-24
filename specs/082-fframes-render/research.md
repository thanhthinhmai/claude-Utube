# Research: fframes render path for Remotion films (082)

All numbers measured on 2026-12-24 on the owner's machine (Windows 11 + WSL2, RTX 5060, 12 logical cores, 48 GB).

## R1. Where the drawing runs

- **Decision**: the drawing program runs on the Windows side and is called from WSL through `cmd.exe` (as the AE
  bridge does); it uses Skia on Vulkan.
- **Rationale**: in WSL, Vulkan lists only Mesa software drivers (lavapipe, no `dzn`); `vulkaninfo` on Windows lists
  exactly one device, `NVIDIA GeForce RTX 5060`, `PHYSICAL_DEVICE_TYPE_DISCRETE_GPU`. fframes picks the first Vulkan
  device, so on this machine it is the GPU.
- **Alternatives**: Mesa `dzn` (Vulkan over D3D12) in WSL: experimental, not in Ubuntu 24.04's packages, would need a
  PPA (system install); tiny-skia CPU in WSL: against the GPU-only rule; D3D backend of Skia: not wired in fframes.

## R2. How frames become SVG without a browser

- **Decision**: bundle the film's stage (`films/<f>/.rm/src/episodes`) with esbuild for Node (platform node,
  `preserveSymlinks: true` because shots import `../../engine`, aliases forcing one copy of react, react-dom, remotion,
  @remotion/player; `@remotion/google-fonts` and `@remotion/fonts` replaced by a no-op `loadFont`), then for each frame
  `renderToStaticMarkup(<Thumbnail component={Main} frameToDisplay={f} … noSuspense />)`.
- **Rationale**: the probe produced the same SVG as Chrome's DOM (only last-digit float differences, ~1e-17) at
  ~13 ms per heavy frame in one process (300 frames in 4.0 s). The kit and coin-flip use no DOM measurement
  (`getBBox`, `document`, `useEffect` only in `cam/data.tsx`, which is the CamData composition, not drawn here).
- **Alternatives**: Chrome DOM dump: 0.4–2 s per frame (slower than Remotion itself); rewriting the kit in Rust:
  ~6,200 lines plus every film's shots.
- **Parallel**: worker threads over frame ranges (12 cores); one bundle per render (a few seconds).

## R3. Markup → one standalone SVG

- **Decision**: a converter in JS (`tools/remotion/svg/tosvg.mjs`) maps each `<div>` to `<g>`: `background-color` →
  full-frame `<rect>`, CSS `transform` (translate, scale, rotate) about the box centre (CSS default origin 50 % 50 %),
  `opacity`, `mix-blend-mode` (screen, multiply, soft-light: seen in the kit) → `style`; the three wrapper divs of the
  Player are dropped (the outer one has `opacity:0` until loaded). Nested `<svg>` stay as they are. Any other CSS
  property on a div, any `<img>`, `<video>`, `<foreignObject>`, HTML text (`<span>`, text in a div) stops the job with
  the shot and the property (FR-005).
- The frame size comes from the composition (`width`/`height` of the episode, e.g. 1080 × 1920 for a short),
  never a fixed 1920 × 1080: the background rect and the transform origin use it.
- **Rationale**: the probe converter (Python) handled every frame of coin-flip tested; a JS converter runs in the same
  worker as the markup, without a second pass. HTML-only components exist only in `kit/cam/board.tsx` (the camera
  board composition, not drawn by this path).
- **CSS `filter:` functions on SVG elements** (`drop-shadow()`, `blur()`, `brightness()` … used by kit/ui, props,
  ink, schematic, and the episode grade): fframes draws them like Chrome (probe sheet `probe/d-sbs.png`), so they are
  passed through. A CSS filter on a div (episode `grade`) is moved onto the `<g>` as `filter` style.

## R4. Fonts

- **Decision**: the drawing program loads font files from `<win_dir>\fonts` on the Windows disk (read at native speed, no
  `\\wsl$`) through its own `MediaProvider::populate_font_source`, and does not use system fonts. The studio
  fetches the kit's three Google faces (Bricolage Grotesque 600/700/800, Fragment Mono 400, Kalam 400/700; OFL) once
  into that folder (`fframes fonts`), plus any `STUDIO.titleFont` file from `public/`.
- **Rationale**: no install into Windows (system software rule); the same faces Remotion loads at render time.
  The probe used a per-user Windows install (done by hand on 2026-12-24), which this replaces.
- **Alternatives**: system fonts (an install); embedding fonts in the binary (rebuild per font).
- **Addendum (2026-12-24, first whole film)**: coin-flip writes `font-family="Fredoka, sans-serif"` (52 places, never
  loaded) and `Arial, …`, `monospace`. Chrome draws these with fontconfig's answer (DejaVu Sans / Serif / Sans Mono on
  WSL); fframes' private font database maps the generic families to "Arial" / "Times New Roman" / "Courier New" and
  drops the text when they are missing (the "FRIDAY" poster vanished). `fframes fonts` now also writes this machine's
  DejaVu faces (regular + bold) renamed to those three families (`ff.rename_font`: a new name table appended, no font
  library), so both paths draw the same face; `fframes status` counts them.

## R5. The drop-shadow halo

- **Decision**: the converter adds `color-interpolation-filters="sRGB"` to every `<filter>` that contains
  `feDropShadow`; verified on real frames by the comparison command (SC-003). If the bar still fails, extend to all
  filters (measured case by case).
- **Rationale**: probe on a dark-outlined circle with the kit's shadow, against Chrome's default rendering:
  fframes as is 33.5 dB PSNR (visible light halo), with sRGB 46.3 dB (no halo), expanded to blur+offset+flood+
  composite+merge 44.8 dB. fframes's linearRGB path for `feDropShadow` lightens the flood.
- **Alternatives**: patch usvgr/fframes (against "use at a pinned version, unmodified"); expansion (worse match).

## R6. Encoding and key frames

- **Decision**: H.264 libx264, crf 16, preset medium, yuv420p, **`YuvMatrix::Bt709`** (fframes defaults to Bt601;
  Remotion writes bt709), the timeline's fps. **One clip per video job** (a part of ~300 frames in `render`, one shot
  in `fix`); no key frames are forced inside a clip. Parts start on shot starts (fixer.parts) and are joined by copy,
  so part starts are key frames. The first `fix` of a fast-path video goes through `splice.py`'s existing encode
  path (a video without key frames at shot starts is encoded once more, with them); later fixes are exact copies.
- **Measured 2026-12-24** (studio-ff, coin-flip 6400–6699): 1 frame 0.35 s, 30 frames 6.1 s, 300 frames 18.8 s.
  fframes cuts a render into segments by length and encodes them in parallel; a short clip runs on few threads, so
  one clip per shot (avg ~90 frames, 315 shots) would cost ~3× the time. The segment cut points cannot be set to shot
  starts (scheduler.rs: segments depend only on the frame count).
- **Alternatives**: one clip per shot (slow, above); a second encode with `-force_key_frames` after every render
  (doubles the encode of every frame); a patched fframes scheduler (against "pinned, unmodified").
- Still frames (ffcompare): one frame encoded with the `png` encoder in a `.mov` (rgb24, lossless); WSL cuts the PNG.

## R7. Transfer of frames

- **Decision**: each worker writes gzipped SVG (`f<frame>.svg.gz`) straight into the part folder on the Windows disk
  (`<win_dir>\jobs\<film>\<part>\svg`, seen from WSL as `/mnt/c/…`); the drawing program reads and inflates them
  (flate2); the folder is removed after the part. One part (`engine.PART` = 300 frames) at a time.
- **Rationale**: 300 heavy frames are 132 MB raw (copied in 1.9 s); gzip cuts SVG ~10×; a whole film raw would be
  ~13 GB. Node frames of the next part can be written while the GPU draws the current one (overlap, later).
- **Alternatives**: stdin pipe (fframes asks frames by index, in parallel); WSL path through `\\wsl$` (slow 9P reads
  for every frame from Windows).

## R8. Sound

- **Decision**: when `F.audio_cacheable(doc)` (no `<Audio>` in the film's own code), the `audio` job is an ffmpeg
  mix of the timeline's `voice`, `sfx`, `music` files at their linear volumes (`voiceVol`, `sfxVol`, `musicVol`,
  default 1), `amix` with `normalize=0`, 48 kHz stereo AAC, cut to `total / fps` seconds. Otherwise the Remotion audio
  pass runs as today (it draws nothing, so the GPU rule does not apply). The specs/050 sound cache key stays the same.
- **Rationale**: the kit's episode plays exactly those three `<Audio>` with constant volumes (kit/episode.tsx).
  SC-004 checks loudness against the Remotion master.

## R9. Pinning and build

- **Decision**: `tools/fframes/Cargo.toml` pins `fframes = "=1.5.0"`, `fframes_skia_renderer = "=1.5.0"` (crates.io;
  1.5.1 is still rc on 2026-12-24) and commits `Cargo.lock`. `sh bin/studio fframes build` runs `cargo build
  --release` on Windows with `FFMPEG_DIR` (FFmpeg **9.0.2** shared, BtbN autobuild 2026-10-31: the 9.1 headers break
  the bindings, `CUarray` unknown) and `LIBCLANG_PATH` from `fframes config`; the binary and the FFmpeg DLLs stay on
  the Windows disk, outside the repo. Build time on this machine: ~1.5 min after the first fetch.
- **Rationale**: the probe built exactly this way; Skia uses its prebuilt binaries (`ganesh, svg, textlayout,
  vulkan, webp` on Windows).

## R10. Speed expectation

- coin-flip 6400–6699: Node 4.9 s (with conversion), transfer 1.9 s, draw + encode 19.2 s (GPU at ~13 %: parsing
  ~450 KB SVG strings per frame is the bottleneck), total 26.0 s against 110.4 s for Remotion (1 tab, the studio's
  setting). Whole coin-flip estimate: ~40 min against ~3 h.
