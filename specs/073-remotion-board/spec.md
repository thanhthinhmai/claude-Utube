# Feature Specification: Board for Remotion films, review before the video (073)

**Feature Branch**: `073-remotion-board` (on top of `072-acting-v2`) · **Created**: 2026-12-17 · **Status**: Draft · **Level**: Full
**Input**: The owner reviewed coin-flip part 1 (after acting v2) and found scene errors only a viewer sees: the kitchen counter and dishes in a place that makes no sense, the coin jumping by itself with no hand tossing it, the dish washing done wrong, the hero sitting in the air on the bed and on the sofa. Each round of fixes cost a GPU video of the part (~20–25 min). The owner: "tao cần mày đẩy lên app như đề xuất để mày QC và tao QC trước khi đến render đỡ mất thời gian". The app already has a Board for After Effects films (stills per shot, pinned notes, "Send notes to Claude"); Remotion films have nothing before the video.

## Findings (2026-12-17)
- All four errors were visible on short runs of still frames of the shot (5 frames a shot); none needed the video.
- A still run of 60 shots × 5 frames takes a few minutes; a GPU video of the same 60 shots takes ~15 min plus ~7 min of mastering.
- Three of the errors sat in parts shared by many shots (the kitchen counter, the bed, the sofa), so one fix changed shots in later chapters too.
- Claude's own 11-point self-check (What If) passed all four: it has no item for physical sense (contact with a seat or floor, what moves a prop, how a task is really done, where furniture stands).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See every shot move before any video (Priority: P1)
For a Remotion film, the owner opens the film's Board on the app and sees, for every shot, a flipbook: a short row of consecutive frames (4–6) that shows the shot's action, grouped by scene or chapter, with the shot's line under it. Building the Board for one chapter takes minutes, not a video render.

**Why this priority**: it is the whole point: errors are seen before the GPU video.

**Independent Test**: build the Board for coin-flip part 1 (S1–S60) and open it on the app: 60 flipbooks in their scenes, each readable as a motion (the coin leaves a hand, a person sits on a seat).

**Acceptance Scenarios**:
1. **Given** a Remotion film with shots drawn, **When** the Board is built for a chapter or a list of shots, **Then** each shot has a flipbook of 4–6 frames spread over the shot (first and last moments included), and the build reports how long it took.
2. **Given** a Board already built, **When** only some shots changed, **Then** only those shots' flipbooks are drawn again.
3. **Given** the app is open on the film, **When** the owner opens the Board, **Then** the flipbooks show grouped by scene (or chapter), in film order, each with its shot id, time and line.

---

### User Story 2 - Claude checks the Board before the owner sees it (Priority: P1)
Before sending the Board, Claude looks at every flipbook and records each shot against the existing 11 self-check points plus four physical-sense points: people sitting or standing touch what holds them (seat, bed, floor, stool); a prop only moves when a hand, a fall or a push moves it; a task is done the way it is really done (washing, writing, eating, tossing); furniture and props stand where they would in that room. A shot that fails is fixed and redrawn before the Board goes to the owner.

**Why this priority**: the four errors the owner found would have been caught here; the owner's time is the scarcest.

**Independent Test**: on coin-flip part 1 as it was before the fixes (backup), the check marks the four known errors as failures on the right shots.

**Acceptance Scenarios**:
1. **Given** a built Board, **When** Claude checks it, **Then** every shot has a recorded result for all 15 points (pass, or fail with what was seen), and the Board cannot be sent while any shot has a failing blocking point.
2. **Given** a shot changed after its check, **When** the Board is opened, **Then** that shot shows as "not checked" again.

---

### User Story 3 - The owner pins notes; Claude fixes only those shots (Priority: P1)
On the app the owner pins a note on a frame of a flipbook (a point and a sentence), as on the After Effects Board, and presses "Send notes to Claude". A fix job starts that changes only the shots with notes, redraws their flipbooks, answers each note (done, or not done and why), and sends the Board back. The owner approves the Board when it is clean.

**Why this priority**: this is the loop that replaces "render, watch, fix, render".

**Independent Test**: pin two notes on two shots of coin-flip part 1, send them; the job touches only those two shots, their flipbooks are new, each note has an answer.

**Acceptance Scenarios**:
1. **Given** notes on shots S5 and S20, **When** the owner sends them, **Then** a fix job is queued with exactly those notes, and notes added while it runs wait for the next round.
2. **Given** a fix job finished, **When** the owner opens the Board, **Then** the two shots show new flipbooks, each note shows Claude's answer, and fixed notes are marked done.
3. **Given** the owner approves the Board, **When** the approval is recorded, **Then** it names the shots and their state at approval.

---

### User Story 4 - The video waits for the Board (Priority: P2)
The full render and the shot fix of a Remotion film with a Board wait until the Board is approved for the shots they would draw. A shot changed after approval needs approval again. Only the owner can skip this for a shot or the film.

**Why this priority**: the gate makes the new order stick; without it a render can still run first.

**Independent Test**: change one approved shot of coin-flip part 1; the render or fix of that shot refuses and names the shot; approving it again lets it run.

**Acceptance Scenarios**:
1. **Given** a film with the Board on and S20 not approved, **When** a fix of S20 (or a full render) is asked for, **Then** it refuses with the shots that wait and how to send them.
2. **Given** the owner exempts a shot from the Board, **When** a render runs, **Then** it runs and the exemption is recorded with its reason.

---

### User Story 5 - A shared part changes: every shot that uses it is shown again (Priority: P2)
When a part used by many shots changes (a room, a seat, a counter, a character helper), the Board lists every shot that uses it, across all chapters, redraws their flipbooks and marks them for check and approval again.

**Why this priority**: three of the four errors were in shared parts; a fix in part 1 silently changed later chapters.

**Independent Test**: change the bed in coin-flip; the Board lists every bed shot in the film, not only part 1, redraws them and marks them unchecked.

**Acceptance Scenarios**:
1. **Given** a change in a shared part, **When** the Board is rebuilt, **Then** the shots reached by the change are the ones redrawn and marked, and the report names the part and the count of shots.

### Edge Cases
- A shot shorter than the frames asked for: the flipbook uses every distinct frame it has (at least 2).
- A frame that draws blank or black: drawn again (as qc does) before it is put on the Board; still blank → shown with a warning.
- A note pinned on a frame of a shot that was redrawn since: kept, shown with "the picture changed since this note".
- The film has no chapters: grouped by scene (consecutive shots with the same set), else in runs of 10 shots.
- Films made before this feature: the Board is off until turned on; nothing changes for them.
- GPU drawing falls back to software: stop and say so (no software drawing of the Board).
- The app is not running: the Board still builds and checks from the command line; sending to the owner waits for the app.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001**: The studio MUST build a flipbook of 4–6 consecutive frames (default 5, spread over the shot from near its start to near its end) for each shot of a Remotion film, for the whole film, a chapter, or a list of shots.
- **FR-002**: A rebuild MUST redraw only the shots whose picture changed (shot code, the shared parts it reaches, its length), and say which and why.
- **FR-003**: The Board MUST group flipbooks by chapter and scene in film order, each with shot id, start time, length and line.
- **FR-004**: The Board MUST hold a check result per shot for 15 points: the 11 What If self-check points and 4 physical-sense points (contact, cause of prop motion, task done right, furniture placement); results are tied to the shot's current state and fall back to "not checked" when the shot changes.
- **FR-005**: Sending the Board to the owner MUST be refused while any shot is unchecked or has a failing blocking point; the 4 physical-sense points are blocking.
- **FR-006**: The owner MUST be able, on the app, to view the Board, pin a note on a frame (a point on the picture and text), remove their notes, send notes to Claude, and approve.
- **FR-007**: "Send notes to Claude" MUST create one fix job with the open notes (in film order, a bounded number per round); notes added while it runs wait for the next round.
- **FR-008**: The fix job MUST change only the shots with notes, redraw their flipbooks, re-check them, and answer every note (done, or not done with the reason); it MUST NOT render video.
- **FR-009**: For a film with the Board on, the full render and the shot fix MUST refuse shots not approved on the Board in their current state, naming them; only the owner can exempt a shot or the film, with a reason that is recorded.
- **FR-010**: When a shared part changes, the Board MUST list every shot of the film that the change reaches (all chapters), redraw them and mark them for check and approval again.
- **FR-011**: Board building MUST draw on the GPU; a fallback to software drawing MUST stop with a clear message.
- **FR-012**: New Remotion films MUST have the Board on; existing films keep it off until it is turned on, and their behaviour is unchanged.
- **FR-013**: Building, checking and fixing on the Board MUST NOT spend ElevenLabs credit or any paid service other than the owner's Claude plan.
- **FR-014**: The film-make skill, the Remotion guide and the user guide MUST describe the new order: shots → Board (Claude checks, owner reviews) → video.

### Key Entities
- **Board**: per film: the flipbooks, the check results, the notes, the state (building, checking, sent, approved, must check again) and the approvals.
- **Flipbook**: per shot: the frames (time of each), the shot's state it was drawn from, the time it was drawn.
- **Check result**: per shot and point: pass or fail, what was seen, where (optional point on a frame), the shot state it applies to.
- **Note**: per shot: the frame and point it is pinned on, the text, the round it was sent in, Claude's answer and done flag.
- **Approval**: the owner, the time, the shots and their states approved; exemptions with reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes
- **SC-001**: The Board of a 60-shot part is built in at most 5 minutes (vs ~22 minutes for its video), and a rebuild of 2 changed shots in under 1 minute.
- **SC-002**: On coin-flip part 1 as it was before the fixes, Claude's check marks all 4 known errors (counter and dishes, coin without a hand, washing, sitting in the air) as failures on the right shots.
- **SC-003**: A round "owner pins notes → Claude fixes → owner sees new flipbooks" for 2–5 shots takes under 10 minutes with no video rendered.
- **SC-004**: After the Board is approved, the part needs one video render to deliver (no render made only to look for scene errors).
- **SC-005**: A change to a shared part lists 100 % of the shots that use it across the film (checked against the film's usage list).
- **SC-006**: Existing Remotion films without the Board render exactly as before (same checks, same hashes, same frames).

## Assumptions
- The flipbook frames are drawn as still frames by the same engine that draws the video, so what the Board shows is what the video will show at those moments.
- 5 frames a shot is enough to read an action; long shots (> 6 s) may get 6.
- The owner reviews on the desktop app; the Board view reuses the After Effects Board's look and pinning.
- The Board check is done by Claude looking at the flipbooks; it is recorded per point like the existing self-check, and the existing self-check of What If films is extended rather than duplicated.
- The trial is coin-flip part 1 (S1–S60); the film is not pushed to the app's library as a finished film until the owner approves (film push is the existing way to sync).
- Built on top of 072 (acting v2), which is not merged yet.
