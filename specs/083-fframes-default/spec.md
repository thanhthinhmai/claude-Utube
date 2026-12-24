# Feature Specification: fframes as the default renderer for new Remotion films

**Feature Branch**: `083-fframes-default`

**Created**: 2026-12-24

**Status**: Draft

**Level**: Full (changes a default for every new film, the desktop installer and constitution principle VII)

**Input**: User description: "fframes thành bộ dựng mặc định cho phim Remotion mới trên máy Windows + WSL (tiếp spec 082, đã merge #106). Phim Remotion mới (remotion new, New film → Remotion trên app, template) ghi "renderer": "fframes" khi máy có đủ phần (fframes status đạt), không thì "remotion" kèm một dòng lý do; phim cũ giữ nguyên Remotion (không tự đổi). Bộ cài app desktop (Windows) mang sẵn studio-ff.exe đã build và một bản FFmpeg shared giấy phép LGPL (không GPL) để chủ xưởng không phải cài Rust, VS Build Tools, LLVM; fframes status/config nhận bản kèm bộ cài; vẫn cho build tay. Sửa hiến pháp (nguyên tắc VII) cho mặc định mới. App: chọn bộ dựng ở New film → Remotion và đổi được trên trang phim (đổi thì video vẽ lại cả phim), trang việc hiện đường dựng và GPU. Bằng chứng: coin-flip 5,3×, firefly-path 4,9×, ifn-full 3,6×, SSIM ≥ 0,982 trên 3 phim; ảnh tĩnh, Board, Design vẫn qua Remotion."

## Background (evidence, 2026-12-24)

Spec 082 (merged #106) added the fast path as an opt-in per film. Measured on the owner's RTX 5060:

| Film | Fast path | Remotion | Picture (SSIM min / median) |
|---|---|---|---|
| coin-flip, 300 frames (6400–6699) | 17.5 s | 93.3 s (5.3×) | 0.984 / 0.990 (30 frames) |
| firefly-path, 60 s, whole film | 68 s | 332 s (4.9×) | 0.982 / 0.989 |
| ifn-full, 16 min, 300 frames (9000–9299) | 8.1 s | 29.1 s (3.6×); whole film drawn in 815 s | 0.984 / 0.991 |

Today the fast path needs the owner to install Rust, the Visual Studio Build Tools, LLVM and an FFmpeg 9.0.2 shared
build, then build `studio-ff` by hand. The FFmpeg build used is GPL and the video is encoded with libx264 (GPL).

## Clarifications

### Session 2026-12-24

- Q: Which video encoder should the bundled fast path use, since an LGPL FFmpeg has no libx264? → A: The NVIDIA GPU encoder (NVENC), with a high-quality setting; picture checked again against Remotion (SSIM bars of SC-004). Videos drawn with the old encoder redraw in full once.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - New Remotion films use the fast path by themselves (Priority: P1)

The owner creates a new Remotion film (on the app's New film → Remotion, or with `remotion new`, with or without a
template). When the machine can use the fast path, the film is set to it and every video render of that film is the
fast one, with nothing to turn on. When it cannot, the film is set to Remotion and the owner sees one line saying why
(for example "no NVIDIA GPU reachable" or "studio-ff not installed") and how to fix it.

**Why this priority**: It is the point of the feature: every new film renders about 4 times faster.

**Independent Test**: On a machine where the fast path check passes, create a film with `remotion new` and on the app;
both films record the fast path; render one and see the record name the fast path and the GPU. On a machine where the
check fails, the same steps record Remotion and print the reason.

**Acceptance Scenarios**:

1. **Given** the fast path check passes, **When** a new Remotion film is created (command line, app, template),
   **Then** the film records the fast path, and the line printed or shown names it.
2. **Given** the check fails (not Windows + WSL, no GPU, missing part), **When** a film is created, **Then** it
   records Remotion and shows one line with the cause and the fix; creating the film never fails because of this.
3. **Given** an existing film with no renderer recorded, **When** it is rendered after this change, **Then** it still
   renders with Remotion, byte for byte as before.

---

### User Story 2 - The installer brings the fast path (Priority: P2)

The owner installs or updates the desktop app on Windows. The fast path's program and the libraries it needs come
with it, so the fast path check passes on a machine with an NVIDIA GPU without installing any build tool.

**Why this priority**: Without it the default only helps the owner's own machine, which has the build tools.

**Independent Test**: On a Windows machine with an NVIDIA GPU and none of the build tools, install the app, open a
terminal of its core, run the fast path check: every part passes; render a short film the fast way.

**Acceptance Scenarios**:

1. **Given** a fresh install, **When** the check runs, **Then** program, libraries, fonts folder and GPU pass with no
   build tool part asked for.
2. **Given** an app update with a newer program, **When** it installs, **Then** the old program is replaced, and a
   render running at that moment is not broken (the update waits or the render finishes first).
3. **Given** the owner built the program by hand (spec 082), **When** the app is updated, **Then** the hand-built one
   is kept if the owner set it in the config, otherwise the bundled one is used; the check says which is in use.
4. **Given** the installer's libraries, **When** the credits and the licence check run, **Then** every bundled part
   has a licence that allows the studio to ship it in the app, with its notice in `CREDITS`.

---

### User Story 3 - Choose and change the renderer on the app (Priority: P3)

On New film → Remotion the owner sees the renderer the film will get (fast path or Remotion) and can pick the other
one. On a film's page the owner can switch the renderer; the page warns that the next render redraws the whole video.
The job page shows which path and GPU drew the last video.

**Why this priority**: Control and trust; the default works without it.

**Independent Test**: Create a film on the app with Remotion picked; switch it to the fast path on its page; render;
the job page shows the fast path, the GPU and that the whole video was redrawn.

**Acceptance Scenarios**:

1. **Given** New film → Remotion, **When** the form opens, **Then** the renderer choice shows the default for this
   machine and the reason when the fast path is not available (the fast path cannot be picked then).
2. **Given** a film's page, **When** the owner switches the renderer, **Then** the film records it, the page says the
   next render draws the whole video again, and nothing is rendered until the owner or the job asks for it.
3. **Given** a rendered video, **When** the job page shows it, **Then** it names the path, the GPU and the time of the
   draw.

---

### Edge Cases

- The machine passed the check when the film was made, then lost the GPU or the program: the render stops with the
  fast path's own message (spec 082: exit 3 or 4); it does not quietly switch to Remotion. The owner can switch the
  film on its page.
- macOS, a Linux machine, or a Client-mode app: the fast path is never the default; Client mode has no core and is
  unchanged.
- Online (team) mode jobs run in containers without the Windows GPU: films made there record Remotion.
- A template saved from a fast-path film: the template does not carry the renderer; the machine that creates the film
  decides.
- A film copied from another machine (film pull/push, app import) keeps what it recorded.
- An app update while the fast path is drawing: the program file in use is not overwritten mid-render.
- The check takes time (it probes the GPU): film creation must not wait more than a few seconds for it; a recent
  result may be reused.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Creating a Remotion film (`remotion new`, with `--whatif` or `--template`, and the app's New film →
  Remotion) MUST record a renderer in the film: the fast path when the fast path check passes on this machine,
  Remotion otherwise.
- **FR-002**: When Remotion is recorded because the check failed, the creation MUST show one line naming the failed
  part and its fix; film creation MUST NOT fail because of the check.
- **FR-003**: Films with no renderer recorded MUST keep rendering with Remotion (unchanged behaviour and output). No
  existing film is changed.
- **FR-004**: An explicit choice MUST win over the default: a flag on `remotion new` and the choice on the app's form.
- **FR-005**: The Windows desktop installer MUST bring the fast path's program and every library it needs at run time,
  placed where the fast path check finds them, so that no build tool is needed.
- **FR-006**: Every bundled part MUST have a licence that lets the studio distribute it inside the app, and MUST be
  listed in `CREDITS` with its notice; the libraries MUST NOT be under the GPL.

- **FR-006a**: The fast path MUST encode video with the NVIDIA GPU encoder at a high-quality setting, the same
  setting for every part of a film so a fix still splices without re-encoding; a video drawn with another encoder
  MUST be redrawn in full on the next render (as "drawn by the other path").
- **FR-007**: The fast path check MUST say whether the bundled or a hand-built program is in use; a hand-built program
  set in the config MUST win; the hand build of spec 082 MUST keep working.
- **FR-008**: An app update MUST NOT replace the program while a fast path render holds its lock; it replaces it after.
- **FR-009**: The app's New film → Remotion MUST show the renderer choice with this machine's default and the reason
  when the fast path is not available.
- **FR-010**: A film's page MUST let the owner switch the renderer, with a warning that the next render redraws the
  whole video; switching MUST NOT start a render.
- **FR-011**: The job page MUST show, for the last video, the path, the GPU and the draw time (from the render record
  of spec 082).
- **FR-012**: Constitution principle VII MUST say that new Remotion films default to the fast path where the machine
  can use it, and that stills, Board, Design and code-played sound stay on Remotion.
- **FR-013**: Templates MUST NOT carry the renderer of the film they were saved from.
- **FR-014**: The user guide article on Remotion video MUST explain the default, how to see and switch it, and what the
  installer brings.

### Key Entities

- **Renderer choice** of a film: fast path or Remotion, recorded in the film; absent means Remotion.
- **Fast path check result**: pass or the first failed part with its fix; which program is in use (bundled or
  hand-built); may be cached for a short time.
- **Bundled fast path**: the program, its libraries and their licences, versioned with the app.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the owner's machine, 100 % of new Remotion films created through the command line, the app and a
  template record the fast path; their first render is drawn by the fast path (render record).
- **SC-002**: On a machine where the check fails, 100 % of new films record Remotion and show the reason; no creation
  fails.
- **SC-003**: Every existing film renders exactly as before (Remotion test suite unchanged and passing; a film with no
  renderer produces byte-identical output).
- **SC-004**: On a Windows machine with an NVIDIA GPU and no build tools, a fresh install passes the fast path check
  and renders a 300-frame range at least 3 times faster than Remotion, with SSIM ≥ 0.97 on 30 sampled frames
  (min) and ≥ 0.98 (median) against Remotion.
- **SC-005**: Film creation with the check takes at most 5 s longer than today.
- **SC-006**: Every bundled part appears in `CREDITS` and the installer's licence check passes with no GPL part.
- **SC-007**: Switching a film's renderer on the app takes one action and the next render's record shows the new path
  and a whole redraw.

## Assumptions

- The fast path, its check, its exit codes and its render record are those of spec 082; this spec changes the default
  and the delivery, not how frames are drawn.
- Only Windows + WSL with an NVIDIA GPU can use the fast path (Vulkan of the Windows driver).
- The program is built once per version in the release pipeline on a Windows build machine (Rust, LLVM, FFmpeg
  libraries) and cached by its source; the owner's machine never builds it unless the owner asks.
- The default fonts folder (fallback faces) is written on first use as in spec 082 (`fframes fonts`), not shipped.
- The app's films are created by the local core (Host mode); online team jobs keep Remotion.
- Ordinary films are short enough that a whole redraw after a switch is acceptable (16 min ≈ 14 min on the fast path).
