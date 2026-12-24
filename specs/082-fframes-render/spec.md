# Feature Specification: fframes render path for Remotion films

**Feature Branch**: `082-fframes-render`

**Created**: 2026-12-24

**Status**: Draft

**Level**: Full (a new way to draw the frames of an engine; constitution VII wording changes)

**Input**: User description: "Bộ dựng lai Node + fframes GPU cho phim Remotion, chạy song song với Remotion. Giữ nguyên kit React/TSX và shots.tsx của phim; Node dựng mỗi khung thành chuỗi SVG (react-dom/server + Thumbnail của @remotion/player, không cần Chrome), chuyển DOM div (nền, transform, mix-blend-mode) thành một SVG; fframes (Rust, MIT, Skia Vulkan trên GPU NVIDIA phía Windows, gọi từ WSL như After Effects) vẽ và mã hoá H.264. Tiếng trộn ngoài (ffmpeg) thay cho <Audio> của Remotion. Phim chọn bộ dựng bằng film.json (ví dụ "renderer": "fframes"); mặc định vẫn Remotion. Các lệnh render, fix (ghép shot), master dùng được bộ dựng mới; GPU-only (rơi về CPU thì dừng)."

## Background (evidence, 2026-12-24)

A probe on the delivered film coin-flip, frames 6400–6699 (10 s, 1080p, the stadium scene, the heaviest of the film),
both paths on the RTX 5060:

| Path | Time for the 300 frames |
|---|---|
| Today: Remotion in Chrome on the GPU (the studio's own render path, one tab) | 110.4 s |
| Probe: the film's code turned into pictures without a browser (4.9 s), copied to Windows (1.9 s), drawn and encoded on the GPU by fframes (19.2 s) | 26.0 s |

- The pictures the browser-free step produced matched what Chrome produced to the last decimal of a few numbers.
- The frames drawn by fframes matched Remotion at SSIM 0.95–0.99 (8 frames across the whole film, 0.954 over the
  300-frame clip). One visible difference: the soft drop shadow around characters' outlines comes out as a faint light
  halo instead of a dark shadow; pupils lean slightly blue.
- fframes reached the GPU only on Windows (Vulkan of the NVIDIA driver); inside WSL only a software Vulkan exists.
- Probe files: `/tmp/claude-1000/s/335970951290/scratchpad/ffx/` (scratch, may be cleared) and
  `C:\Users\APC\fframes-test` (the test crate `examples/svgdir`, `build.bat`, `run.bat`, FFmpeg 9.0.2 shared, LLVM).

## Clarifications

### Session 2026-12-24

- Q: How close must a frame drawn by fframes be to the Remotion frame before films are delivered with it? → A: every
  sampled frame SSIM ≥ 0.97, median ≥ 0.98, and no light halo around outlines on the side-by-side sheet (SC-003).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Render a whole Remotion film the fast way (Priority: P1)

As the studio owner, I mark a Remotion film to use the fast render path and run the usual render command. The film
comes out as one master video with its sound, the same length and frame count as a Remotion render, looking the same,
in a fraction of the time. Films that are not marked render exactly as today.

**Why this priority**: The full render is the slowest step of a long film (hours for a 16-minute episode). Cutting it
is the whole value; everything else builds on a correct full render.

**Independent Test**: Mark one finished film (coin-flip), render it with the fast path and with Remotion, then compare
time, frame count, length, picture similarity on sampled frames and loudness.

**Acceptance Scenarios**:

1. **Given** a Remotion film marked for the fast path and a machine whose GPU the fast path can reach, **When** the
   owner runs the film's render, **Then** a master video with sound is written, with the same frame count, size and
   frame rate as the film's timeline, and the run reports how long it took and which GPU drew it.
2. **Given** a Remotion film that is not marked, **When** the owner renders it, **Then** the render runs through
   Remotion as today, with no change in output or behaviour.
3. **Given** a marked film, **When** the fast path can reach no GPU (only a software or CPU renderer), **Then** the
   render stops before drawing any frame, says why, and says how to fix it; it never falls back silently to the CPU.
4. **Given** a marked film on a Windows + WSL machine, **When** a part of the fast path is not installed (the drawing
   program, its runtime libraries, the fonts the film uses), **Then** the render stops and names each missing part and
   how to install it; the studio installs nothing on its own.
5. **Given** a marked film on a machine that is not Windows + WSL (macOS, plain Linux), **When** the owner renders it,
   **Then** it renders through Remotion and the first log line says the fast path is not available on this machine.
6. **Given** a marked film whose code uses something the fast path cannot draw, **When** the owner renders it,
   **Then** the render stops before drawing and names the shot and the unsupported thing, instead of producing a
   wrong picture.

---

### User Story 2 - Fix a few shots and splice them (Priority: P2)

As the owner fixing notes on a marked film, I re-render only the shots that changed and they are spliced into the
master by frame, like `remotion fix` does today, keeping one previous master.

**Why this priority**: Most renders after the first are fixes; they must be fast too, and they must splice cleanly.

**Independent Test**: On a marked film, change two shots, run the fix for those two shots, and check that only their
frames changed in the new master and the cuts are frame-exact.

**Acceptance Scenarios**:

1. **Given** a marked film with a master, **When** the owner fixes shots S20 and S25, **Then** only those shots are
   drawn again, the new master differs from the old one only inside those shots' frames, and the previous master is
   kept.
2. **Given** a marked film on the full workflow (specs/076), **When** a part is rendered or the master is joined from
   the parts, **Then** the fast path is used for each part and the join is frame-exact.

---

### User Story 3 - Same look as Remotion (Priority: P3)

As the owner, I can switch an existing film to the fast path without its look changing: shadows, glows, blends and
text come out as they do in Remotion, and a side-by-side check tells me how close each sampled frame is.

**Why this priority**: The probe shows the fast path is already close; the remaining differences (drop shadow halo,
pupil tint) must be fixed before films are delivered with it, and a check keeps them fixed.

**Independent Test**: Run the comparison on sampled frames of two delivered films; every sampled frame meets the
similarity bar and the side-by-side sheet shows no halo around outlines.

**Acceptance Scenarios**:

1. **Given** a marked film, **When** the owner runs the comparison, **Then** the studio draws sampled frames both ways,
   reports the similarity of each, writes a side-by-side sheet, and fails the check when a frame is below the bar.
2. **Given** a frame with the kit's soft drop shadow on dark outlines, **When** it is drawn by the fast path, **Then**
   the shadow is dark like in Remotion (no light halo).

---

### Edge Cases

- The film's code changed since its last bundle: the fast path draws the current code (the probe showed blinks that
  differed because the Remotion bundle was older); the comparison must use one code version for both paths.
- A shot uses a picture or video file, a font not installed for the fast path, or a CSS effect the conversion does not
  handle: stop with the shot and the reason (Story 1, scenario 6).
- The film has a portrait frame (1080 × 1920): the fast path keeps the film's own size.
- The film has the 3D camera (`withCam`): drawn like any other shot; its camera data and boards still come from
  Remotion.
- The GPU breaks in the middle of a render (driver reset, out of memory): the render fails with the frame where it
  stopped; no partial master replaces the old one.
- Two renders at once on the same machine: the second refuses with "a fast-path render is running (<film>)" (one
  lock for the drawing program).
- The desktop app on a Client machine or on macOS: out of scope (see Assumptions); a marked film there renders with
  Remotion and says so (Story 1, scenario 5).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A Remotion film MUST be able to choose its render path in `film.json` (`"renderer": "fframes"`);
  without the key, or with `"remotion"`, the film renders through Remotion exactly as today.
- **FR-002**: The fast path MUST draw each frame from the film's own code (kit and shots) without a browser, with no
  change to that code.
- **FR-003**: The fast path MUST draw the frames on the GPU and stop with a clear reason when only a software or CPU
  renderer is reachable (same rule as Remotion renders today).
- **FR-004**: On a Windows + WSL machine, before drawing, the fast path MUST check that its parts are present (drawing program, runtime libraries,
  the film's fonts) and name each missing one with how to install it; it MUST NOT install system software. On any other machine a marked film renders through Remotion with a one-line
  notice.
- **FR-005**: Before drawing, the fast path MUST check that every shot uses only things it can draw; any other thing
  stops the render with the shot and the thing named.
- **FR-006**: The film's sound (voice, effects, music, with their volumes) MUST be mixed and joined to the picture so
  the master sounds like the Remotion master of the same film.
- **FR-007**: The commands that make videos of a Remotion film (render, fix of named shots, parts, master from parts)
  MUST work with the fast path, with the same outputs, names and frame-exact splice points as today.
- **FR-008**: Stills, boards, flipbooks, camera data and design sheets stay on Remotion in this feature.
- **FR-009**: The kit's soft drop shadow, glows, blend layers and text MUST look as in Remotion (meet SC-003).
- **FR-010**: A comparison command MUST draw sampled frames both ways from the same code, report per-frame
  similarity, write a side-by-side sheet, and exit non-zero when a frame is below the bar.
- **FR-011**: Every render report MUST say which path drew the film, which GPU, and how long each stage took.
- **FR-012**: `CREDITS` MUST list fframes (MIT) and the FFmpeg build it uses, with their terms; the constitution's
  principle VII MUST be amended to say Remotion films may be drawn by either path.
- **FR-013**: The studio's guide for making a Remotion video (docs/guide) MUST say how to turn the fast path on and
  what it needs on the machine.

### Key Entities

- **Render path choice**: per film, in `film.json`; `remotion` (default) or `fframes`.
- **Frame picture**: one standalone vector picture per frame, made from the film's code; the unit the fast path draws.
- **Render report**: path, GPU name, frames, time per stage (pictures, transfer, drawing and encoding, sound), result.
- **Comparison report**: sampled frames, similarity per frame, bar, side-by-side sheet, pass or fail.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On coin-flip frames 6400–6699 the fast path renders at least 3 times faster than the Remotion render of
  the same frames on the same machine (probe: 26 s against 110 s).
- **SC-002**: A whole marked film (coin-flip, 29,164 frames) renders to a master with sound with the same frame count
  and length (± 1 frame) as its timeline, in under one third of the Remotion time for the same film. The Remotion time
  is estimated from timed Remotion renders of 3 spread 300-frame ranges of the film (`ffcompare --bench`), scaled to
  the film's length, instead of a 3-hour full Remotion render.
- **SC-003**: On 30 frames sampled across coin-flip and one other delivered Remotion film, drawn from the same code,
  every frame has SSIM ≥ 0.97 against Remotion and the median is ≥ 0.98; no light halo around dark outlines on the
  side-by-side sheet.
- **SC-004**: The master's loudness is within 0.5 LU and its true peak within 0.5 dB of the Remotion master of the
  same film; voice starts within 1 frame of the same place.
- **SC-005**: A fix of 2 shots changes only those shots' frames in the master (every other frame identical after
  decode) and the cuts land on the same frames as a Remotion fix.
- **SC-006**: With no GPU reachable, or with a part missing, the render stops in under 30 s with a message naming the
  cause and the fix; no frame is drawn and the old master is untouched.
- **SC-007**: Films without the key render byte-for-byte as before (tests of the Remotion path unchanged and passing).

## Assumptions

- The fast path runs on the owner's Windows + WSL machine with an NVIDIA GPU; its drawing program runs on the Windows
  side (like After Effects), because inside WSL only software Vulkan exists. macOS, Linux without WSL and the desktop
  app's Client machines are out of scope; they render marked films with Remotion and say so.
- The owner installs what the fast path needs once (the Rust toolchain and C++ build tools to build the drawing
  program, LLVM, the FFmpeg 9.0 shared build); the studio checks and reports, it does not install. Shipping a
  prebuilt drawing program is a later step.
- fframes is used as an outside program at a pinned version; the studio does not change its code (same spirit as
  constitution VI). Its source and build live outside the repo.
- Remotion stays installed and stays the default; nothing is removed.
- The kit's drawing is plain vector (no picture measuring, no browser-only features); the probe found no such use in
  the kit or coin-flip. A shot that needs one is stopped by FR-005.
- The Remotion license and version stay as they are; this feature does not touch them.
