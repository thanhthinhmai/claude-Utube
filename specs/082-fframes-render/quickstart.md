# Quickstart: validate the fframes render path (082)

## Prerequisites (owner, once; the studio installs nothing)

- Windows: Rust (`winget install Rustlang.Rustup`), Visual Studio 2022 Build Tools with C++
  (`winget install Microsoft.VisualStudio.2022.BuildTools --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"`),
  LLVM (`winget install LLVM.LLVM`), the FFmpeg **9.0.2** shared build (BtbN autobuild 2026-10-31,
  `ffmpeg-n9.0.2-39-g7adfbe40dc-win64-gpl-shared-9.0.zip`) unzipped anywhere. All done on 2026-12-24.
- An NVIDIA GPU with its Windows driver (Vulkan).

```sh
sh bin/studio fframes config --ffmpeg 'C:\Users\APC\fframes-test\ffmpeg-n9.0.2-39-g7adfbe40dc-win64-gpl-shared-9.0'
sh bin/studio fframes fonts
sh bin/studio fframes build
sh bin/studio fframes status          # every line ✓, "gpu NVIDIA GeForce RTX 5060 (discrete)", exit 0
```

## Unit tests (no GPU)

```sh
sh tests/remotion/run.sh              # includes test_ffpath.py; the Remotion tests stay green (SC-007)
```

## US1: a whole film (SC-001, SC-002, SC-004)

1. Speed on the probe range: `sh bin/studio remotion ffcompare coin-flip --bench 6400:6699` prints the Remotion time
   and the fframes time for the same 300 frames → ratio ≥ 3.
2. Turn the path on for a copy of coin-flip (`films/coin-flip-ff`, `film.json → "renderer": "fframes"`), then
   `sh bin/studio remotion render coin-flip-ff --fresh`. Expect: `path fframes · gpu NVIDIA GeForce RTX 5060`,
   29,164 frames, time < ⅓ of the Remotion render of coin-flip (its `out/build.json` / logs).
3. Loudness: `ffmpeg -i <master> -af ebur128=peak=true -f null -` on both masters → within 0.5 LU, true peak within
   0.5 dB.

## US1 failure cases (SC-006)

- Rename the binary on Windows → `remotion render` exits 4 in < 30 s naming `binary` and `sh bin/studio fframes build`.
- `STUDIO_FF_FAKE_DEVICE=cpu` (test hook) → exit 3 "no GPU", no frame drawn, old master untouched.

## US2: fix (SC-005)

Change S20 and S25 of coin-flip-ff (a colour), `sh bin/studio remotion fix coin-flip-ff S20,S25`; decode old and new
raw videos and compare frame hashes: only the frames of S20 and S25 differ; `out/.prev/` holds the old one.

## US3: look (SC-003)

`sh bin/studio remotion ffcompare coin-flip --frames 30` and the same on a second delivered film (a 3D-camera one,
e.g. `paper-plane`) → every frame ≥ 0.97, median ≥ 0.98, exit 0; open `out/ffcompare/sheet.jpg`: no light halo around
dark outlines.
