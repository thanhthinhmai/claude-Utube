# Feature Specification: Deep style learning (whole videos, multi-frame labels, measured depth, color script, script beats)

**Feature Branch**: `042-deep-style-learn` · **Created**: 2026-11-28 · **Status**: Draft · **Level**: Full

**Input**: "I need everything measured for all 12 videos: picture, color, camera angles, dialogue. The goal is to learn
how the channel makes its videos; you must watch really carefully. Research the best ways to learn from video."

## Context

The bright-suburb style (set `whatif-long`, 12 videos, 11–20 min each) was learned from **3 minutes per video**
(`set.json → max_seconds` 180, five pieces spread over the video). Frame colour, shots, labels, craft and transcript
all came from those 36 minutes; only sound effects covered the whole videos. Labels used **one middle frame per
shot**, so a push-in or a scale change inside a shot was missed, and depth/staging was a single labeler guess. The
film lie-sense then failed `qc depth` on 37 shots (flat stage plates), measured against that thin reference.

Research (2024–2026, see `research.md`) points to five changes: multi-frame strips labelled twice with agreement
(ShotBench categories; camera move stays measured, CameraBench), measured monocular depth per shot
(Depth Anything V2 Small, Apache-2.0), script beats aligned to shots, a per-shot palette and colour script, and a
second cut detector (TransNetV2, MIT) with disagreements sent to review.

## User Scenarios & Testing

### User Story 1 - The whole of every reference video is measured (Priority: P1)

The owner asks to learn a channel "properly". Every step of style learning (frame colour and motion, shots, labels,
craft, camera, transcript, sound) covers each video from its first to its last frame, not a 3-minute sample.

**Independent Test**: learn a set of 2 short test videos with whole-video measuring: every step's output spans
0 → duration (last shot ends within 1 s of the end, transcript words reach the last spoken second).

**Acceptance Scenarios**:

1. **Given** a set whose videos are up to 30 min, **When** it is fetched with whole-video measuring, **Then**
   `measure`, `shots`, `craft`, `camera` and `transcribe` cover each video to its end.
2. **Given** a set learned earlier from 3-minute samples, **When** it is learned again whole, **Then** the old
   measurements are kept as a backup and every downstream file is rebuilt; shot ids may change and every label,
   evidence frame and camera reference is rebuilt with them (none points to a shot that no longer exists).
3. **Given** a style saved from the old sample, **When** it is saved again (`learn save --update`), **Then** the
   change log keeps every old correction line and records that the measuring went from sampled to whole.

### User Story 2 - Each shot is labelled from several frames, twice, with agreement (Priority: P1)

The labeler sees a strip of 3–5 frames per shot (first, ¼, middle, ¾, last), uses the ShotBench categories
(shot size, framing, angle, lens, lighting, composition) and the measured camera move as a given fact. Each shot is
labelled in two passes with the frames in a different order; a label is kept only when both agree (scale within one
step); disagreements are listed for the owner and put on a review sheet.

**Independent Test**: on a test video with a known push-in shot (wide → medium) and a known static shot, the strip
labels give the push-in a start and end scale, the static shot one scale, and the agreement report lists any
disagreement with its strip.

**Acceptance Scenarios**:

1. **Given** a shot whose scale changes inside it, **When** it is labelled, **Then** it has a start and an end scale.
2. **Given** two passes disagree on a shot, **When** the set summary is built, **Then** that shot is left out of the
   style's shares and listed on a review sheet with both answers.
3. **Given** the measured camera move of a shot, **When** it is labelled, **Then** the label never contradicts it
   (the labeler gets it as a fact and does not choose the move).
4. The same strip labeler is used for reference videos and for films (`qc shots`, `qc depth`).

### User Story 3 - Depth and staging are measured, not guessed (Priority: P1)

Each reference shot and each film shot gets measured depth numbers from a local depth model on 3 frames:
layer count, depth spread, foreground share, subject position (distance to the thirds lines, headroom).
The style stores their distribution per shot size; `qc depth` compares a film's shots with the same measure.

**Independent Test**: a flat test frame (one wall behind a figure) and a deep one (foreground seats, figure, far wall)
give fewer layers and a smaller spread for the flat one; `qc depth` passes the deep one and blocks the flat one
against a style whose reference is deep.

**Acceptance Scenarios**:

1. **Given** a reference set, **When** depth is measured, **Then** each shot has layers, spread, foreground share and
   subject position, and the style has their p25/median/p75 per shot size, with evidence frames.
2. **Given** a film shot shallower than the reference p25 at its size, **When** `qc depth` runs, **Then** it blocks
   with the measured numbers and the reference numbers, and the fix hint.
3. **Given** the depth model is not installed, **When** depth is asked for, **Then** the command says how to install it
   (`sh bin/studio deps …`) and exits with a distinct code; nothing else breaks.

### User Story 4 - Script beats aligned to shots (Priority: P2)

From the whole transcript with word times, each video is split into beats (hook, promise, escalation steps, turn,
payoff, ending) by the structure labeler; each beat carries its shots, length, words per minute, pauses and cut rate.
Only structure is written (beat kinds, lengths, rates), never a sentence of the channel.

**Independent Test**: on a test transcript the beats cover the video without gaps, each beat lists its shot ids, and
`check-names` finds no channel text in the output.

**Acceptance Scenarios**:

1. **Given** a whole transcript, **When** beats are built, **Then** every second belongs to one beat and every shot to
   the beat it starts in.
2. **Given** the beats of 12 videos, **When** the style is written, **Then** `STRUCTURE.md` gives per-beat shares of
   length, shots per beat, wpm and cut rate with ranges, measured on whole videos.

### User Story 5 - Colour script and palette per shot (Priority: P2)

Each shot gets a small palette (perceptual colour space, 5 colours with shares) and a lighting key (luma p5/p50/p95,
contrast, warm/cool). Each video gets a colour-script strip (one swatch per shot, width by length). The style stores
the palette and how colour changes across the film's parts.

**Independent Test**: a test video of a warm part then a cool part gives a colour script whose swatches turn from warm
to cool at the cut, and a palette whose top colours match the frames.

**Acceptance Scenarios**:

1. **Given** a measured set, **When** colour is summarised, **Then** each video has `color-script.jpg` and each shot a
   palette, and the style has the set palette and per-part colour shifts with evidence.

### User Story 6 - A second cut detector with review of disagreements (Priority: P3)

Cuts are found by the current detector and by a second one; cuts only one of them finds are put on a review sheet
(frames around the cut) so graphic overlays and dissolves do not break shot statistics.

**Independent Test**: a test video with a hard cut, a dissolve and a text card popping on a still shot: both find the
hard cut, the dissolve is found, the text card is not counted as a cut, and any disagreement is on the sheet.

**Acceptance Scenarios**:

1. **Given** the two detectors disagree on a cut, **When** shots are built, **Then** the cut is listed for review and
   the owner's decision (or the default rule) is recorded.

### Edge Cases

- A video over 30 min: refused with a clear message (today's limit is 1800 s), or measured in parts if the owner asks.
- Memory: whole videos must be measured in a streaming way; 11 GB RAM under WSL2 must be enough for a 20-min 720p
  video.
- After `learn clean` (videos deleted), strips and evidence frames needed later are kept; full-size frames are not.
- Depth on flat 2D art can be ambiguous: the measure is calibrated on reference frames and its numbers are compared
  only like with like (reference vs film, same tool).
- Opus only: every Claude call (labels, beats) uses Opus 5.5; no other model provider.
- Copyright: no sentence, name or title of the reference channel outside `references/`; strips and sheets of
  reference frames stay in `references/` (or in the style only as small evidence frames, as today).

## Requirements

### Functional Requirements

- **FR-001**: Style learning MUST be able to measure whole videos (every step from the first to the last frame), set
  per reference set; whole is the default for new sets.
- **FR-002**: Re-learning a set whole MUST back up the old measurements and rebuild every dependent file (shots,
  labels, craft, camera, evidence, summaries) so no reference points to a missing shot.
- **FR-003**: The shot labeler MUST label each shot from a strip of 3–5 frames, with the ShotBench categories, and get
  the measured camera move as a fact.
- **FR-004**: Labels MUST come from two passes with different frame orders; only agreeing labels enter the style's
  shares; disagreements MUST be listed with both answers and a review sheet.
- **FR-005**: Shots whose scale changes MUST carry a start and an end scale.
- **FR-006**: A local depth measure MUST give, per shot (3 frames): layer count, depth spread, foreground share,
  subject position (thirds distance, headroom), for reference videos and for films alike.
- **FR-007**: The style MUST store the depth distribution per shot size (p25/median/p75, n, evidence frames);
  `qc depth` MUST block a film shot below the reference p25 at its size with the measured and reference numbers.
  Sizes with fewer than 5 reference shots only warn (as today). Exceptions stay owner-only, per shot.
- **FR-008**: Beats MUST be built from whole transcripts and aligned to shots; outputs hold structure only.
- **FR-009**: Each shot MUST get a palette and lighting key; each video a colour-script image; the style a palette and
  per-part colour shifts.
- **FR-010**: A second cut detector MUST run beside the current one; disagreements MUST be listed for review.
- **FR-011**: New local models MUST be free, run on CPU (Intel iGPU, no NVIDIA), have licences that allow the studio's
  use, be installed only through `sh bin/studio deps …`, and be credited in `CREDITS`.
- **FR-012**: Every new measure MUST be written with evidence (frame or strip reference) per Constitution VIII.
- **FR-013**: Existing styles and films MUST keep working: a style without the new blocks falls back to today's checks.

### Key Entities

- **Shot strip**: 3–5 frames of one shot, with times; kept in the set's profile.
- **Strip label**: two passes per shot (scale start/end, framing, angle, lens, lighting, composition), agreement flag.
- **Depth measure**: per shot: layers, spread, fg share, subject thirds distance, headroom, frames used.
- **Beat**: video, kind, t0/t1, shots, wpm, pauses, cut rate.
- **Shot palette / colour script**: 5 colours with shares, lighting key; strip image per video.
- **Cut review**: cut time, which detector found it, frames, decision.

## Success Criteria

### Measurable Outcomes

- **SC-001**: For `whatif-long`, measured seconds = the sum of the 12 videos' lengths (≈ 9,350 s, was 2,160 s), and
  every video's last shot ends within 1 s of its end.
- **SC-002**: Two-pass agreement (same scale or one step, same angle) ≥ 85 % of shots; every disagreement is on a
  review sheet.
- **SC-003**: On a hand-checked sample of 40 reference shots, strip labels match the owner/Claude check on scale in
  ≥ 90 % (one middle frame today: measured in the same sample for comparison).
- **SC-004**: The depth measure separates a flat and a deep version of the same set (layers and spread lower for the
  flat) on ≥ 9 of 10 test pairs.
- **SC-005**: Depth for the 12 videos runs in ≤ 2 h on the owner's machine (CPU), once; a 163-shot film in ≤ 15 min.
- **SC-006**: `check-names` passes on every new file; no channel sentence in beats, STRUCTURE.md or labels.
- **SC-007**: All 8 test suites pass; old styles without the new blocks still pass `qc depth` / `qc shots` as before.

## Assumptions

- The 12 videos are already on the machine at full length (re-fetched 2026-11-28) and stay until the learning is done.
- Opus 5.5 through the owner's Claude login is used for labels and beats (no money spent beyond the subscription).
- Depth Anything V2 **Small** (Apache-2.0) and TransNetV2 (MIT) are the chosen models; larger Depth Anything models
  (CC-BY-NC) are not used.
- Pose estimation and other video LLM providers are out of scope (poor on cartoons; Opus-only rule).
