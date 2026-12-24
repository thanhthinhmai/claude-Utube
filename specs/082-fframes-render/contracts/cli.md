# Contract: studio commands (082)

Exit codes follow `RmError`: 0 ok, 1 check failed, 2 bad input, 3 no GPU (software), 4 a part missing (deps).

## `sh bin/studio fframes status`
Lists each part and its state, one line each, then a verdict:
`windows` (cmd.exe reachable) · `gpu` (Vulkan device name and type; CPU/virtual → ✗) · `ffmpeg` (9.0.x shared at
`ffmpeg_dir`) · `cargo` + `msvc` + `llvm` (build only) · `binary` (built, up to date with `tools/fframes/src`) ·
`fonts` (the kit's faces in the fonts folder). A missing part prints how to install it (FR-004). Exit 0 when the
render path is usable, 4 when a part is missing, 3 when the only device is not a GPU. `--json` prints the same as one
object.

## `sh bin/studio fframes config [--ffmpeg <win path>] [--libclang <win path>] [--win-dir <win path>]`
Writes `.studio/fframes.json`; prints the values.

## `sh bin/studio fframes build`
Runs `cargo build --release` for `tools/fframes` on Windows (sources copied to `<win_dir>\src`), copies the binary and
the FFmpeg DLLs into `<win_dir>\bin`, records `built`. Never installs a toolchain: a missing one → exit 4 with how to
install it.

## `sh bin/studio fframes fonts`
Fetches the kit's Google faces (OFL) into the fonts folder; idempotent.

## `sh bin/studio remotion render|fix|part|master …` (unchanged commands)
For a film with `"renderer": "fframes"` the video jobs go through the fast path; output names, records and the master
step are as today. Extra log lines: `path fframes · gpu <name>` at the start and `stages: svg … transfer … draw … sound …`
at the end. Exit 3 when no GPU, 4 when a part is missing, 1 when a shot uses something the path cannot draw (the
message names the shot and the thing).

## `sh bin/studio remotion ffcompare <film> [--frames 30] [--at 600,6500,…]`
Draws the frames both ways from the current code (Remotion stills on the GPU, fframes stills), writes
`out/ffcompare/report.json` and `sheet.jpg`, prints one line per frame and the verdict; exit 1 when below the bar
(min 0.97, median 0.98, SC-003).

`--bench A:B` instead of stills: renders frames A..B as video both ways (Remotion one tab as `render` does, and the
fast path), prints both times and the ratio (SC-001); nothing in the film is replaced.

## Test hooks (env)
`STUDIO_FF_FAKE=<script>`: run this script instead of `studio-ff.exe` (tests, like `rmfake.py`);
`STUDIO_FF_FAKE_DEVICE=cpu|none`: the probe answers a CPU device / no device (SC-006).
