# Feature Specification: qc shots never measures a blank frame of a Remotion film

**Feature Branch**: `053-qc-blank-frames`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Sửa lỗi QC shots cho tao" — on the long film `thousand-days`, `qc shots` sometimes blocked on frames that were blank (only the background, grain and vignette) or black, while the real video at the same second was fine: once 147 black frames from S41 to the end, then a single blank S99, then a single blank S167 on the next run. Each time the film had to be checked by hand and re-run.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A blank drawing is drawn again, not reported as a film problem (Priority: P1)

The studio owner (or Claude in the film flow) runs `qc shots` on a Remotion film whose frames are drawn by Remotion (no current raw video). When the browser hands back a frame that is blank or black although the shot is not, qc draws that frame again in a fresh browser and measures the good drawing. The shot is reported only when the picture really is flat or dark.

**Why this priority**: a false block stops the film at the Shots gate, costs a full re-measure (~2–5 min) and hand checks of the video each time, and a reused blank frame keeps blocking later incremental runs.

**Independent Test**: with the drawing faked so that some frames come back blank on the first draw, `qc shots` passes and lists those frames as drawn again; with a shot that is genuinely dark or flat, it is drawn again once, comes back the same, and is still reported by the normal rules.

**Acceptance Scenarios**:

1. **Given** a Remotion film in still mode and a first draw where one frame is blank, **When** `qc shots` runs, **Then** that frame is drawn again in a new browser, the good drawing is measured, no problem is reported for that shot, and the output says one frame was drawn again.
2. **Given** a first draw where every frame from some shot onwards is black (the browser broke mid-run), **When** `qc shots` runs, **Then** all those frames are drawn again in one new browser and measured from the redraw.
3. **Given** a shot that is really near-black or flat (a title on a dark ground without bright text, a night shot), **When** `qc shots` runs, **Then** it is drawn again at most twice, the drawings match, the frame is kept as the shot's real picture and the normal `dark`/`flat` rules apply to it.
4. **Given** frames cut from the current raw video (video mode), **When** `qc shots` runs, **Then** nothing changes (no redraw step).

### Edge Cases

- The redraw comes back blank again, the same as the first: the drawing is consistent, so it is kept as the shot's picture and the normal `dark`/`flat` rules report it (nothing is hidden). Drawings that differ but stay blank or black (e.g. black, then blank) are drawn up to 3 times in all; the one with the most content is kept and the output says the frame stayed blank after 3 draws, so a person looks at it.
- Many suspect frames (a broken browser): they are drawn again together in one new browser, not one browser per frame.
- A film whose frames are all legitimately dark (whole-film night look): each is drawn again once; the extra time stays within the limit in SC-003.
- The browser falls back to software for the redraw: same rule as the first draw (the mode is reported as now).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: After Remotion draws the qc frames of a film (still mode), the studio MUST measure each drawn frame's luma range and mark it suspect when it looks blank or black: brightest-to-darkest range under 80 (of 255), or mean luma under 3.
- **FR-002**: Suspect frames MUST be drawn again together in a new browser process, up to 2 more times while any stay suspect.
- **FR-003**: For each suspect frame the studio MUST keep the drawing with the largest luma range; a frame whose drawings all come back alike is the shot's real picture and is measured by the normal rules.
- **FR-004**: The frames job result MUST list the frames that were drawn again and those still suspect after the last draw; `qc shots` MUST print one line with the counts (only when non-zero).
- **FR-005**: Frames cut from the raw video (video mode) MUST NOT go through this step.
- **FR-006**: The incremental baseline (specs/050, 051) MUST record the kept drawing (its hash), so a later run never reuses a blank drawing.

### Key Entities

- **Suspect frame**: a drawn qc frame whose luma range is under 80 or mean under 3; attributes: key, draws (1–3), kept range.

## Success Criteria *(mandatory)*

- **SC-001**: In the test with blank first draws, `qc shots` reports 0 frame problems and names every redrawn frame (100 % of injected blanks recovered).
- **SC-002**: A genuinely dark or flat shot is still reported by `dark`/`flat` (no problem hidden by the redraw).
- **SC-003**: On a film with no blank draws, the extra time is only the measuring (≤ 3 s for 187 frames); each suspect frame adds at most two redraws.
- **SC-004**: All existing suites still pass (`tests/run.sh`, `tests/remotion/run.sh`, `tests/filmcheck/run.sh`, `tests/render/run.sh`, `tests/ae/run.sh`).

## Assumptions

- The blank and black drawings come from the browser (paint not done, or the GPU context lost mid-run); they could not be reproduced on demand (3 runs × 187 frames on `thousand-days` were all good), so the fix detects and redraws instead of changing the renderer.
- Thresholds measured on `thousand-days`: the 187 good frames have a luma range of at least 120 (S4); titles with dark grounds keep ~238 because of their bright text; the blank frames were background + grain + vignette only.
- Measuring uses ffmpeg (already required), no new dependency.
