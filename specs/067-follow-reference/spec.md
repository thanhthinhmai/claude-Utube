# Feature Specification: Follow a reference video, as studio commands

**Feature Branch**: `067-follow-reference`

**Created**: 2026-12-15

**Status**: Draft

**Input**: User description: "Ok làm đủ quy trình" after the owner asked what the full workflow behind the ifn-follow film is and whether it takes the reference's transcript from YouTube. The ifn-follow film (one shot per setting of the reference "What If You Were Reborn With Infinite Money?", `references/ifnation-reborn/`) was made with throw-away scripts that only work for that reference: `linemap.py` (the reference's lines per shot, from a transcript the owner pasted by hand), `mkfollow.py` (the film's camera from the reference's measured camera), `compare.py`, `strip.py`, `sbs.py` (checks against the reference), a hand-made table of word frames per shot for the acting, a sound plan typed by hand from `learn sfx`, and a hand copy to the desktop app that overwrote five fixes the owner had made there. This feature turns that workflow into studio commands that work for any reference.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The reference's lines and sound markers are learned, not pasted (Priority: P1)

The owner gives a reference set (a YouTube video already in `references/<set>/`). The studio fetches the video's captions from YouTube itself (the uploader's captions first, the automatic ones otherwise), keeps the bracketed sound markers they carry (`[music]`, `[crying]`, `[laughter]`, `[screaming]`…), places every sentence and marker on the precise word times of the studio's own speech-to-text, and then gives each shot of the reference the sentences said over it and the markers that fall in it. Nobody pastes a transcript.

**Why this priority**: the acting of a film that follows a reference is decided by what is said over each reference shot (the first acting pass, from pictures only, acted 9 of 23 shots wrong), and the sound plan needs the markers, which the speech-to-text does not produce. Every later step reads this.

**Independent Test**: on `ifnation-reborn` with a recorded caption file standing in for YouTube, run the captions step and the lines step: each reference shot gets its sentences and markers; compare against the hand-made `profile/rep-lines.json` of the ifn-follow work.

**Acceptance Scenarios**:

1. **Given** a reference whose YouTube page has captions, **When** the owner runs the captions step, **Then** a captions file is written with every caption sentence, its start and end on the speech-to-text word times, its source (uploader or automatic), and the list of markers with their times; the step prints how many sentences and markers it found.
2. **Given** a reference with no captions on YouTube (or no network), **When** the captions step runs, **Then** it says so and the lines step still works from the speech-to-text words alone (sentences split at punctuation and pauses), with no markers.
3. **Given** captions and the reference's shots, **When** the owner runs the lines step, **Then** every shot lists the sentences spoken over it (a sentence that spans a cut belongs to the shot holding most of it, and is named in both) and the markers inside it.
4. **Given** the speech-to-text words are missing, **When** the captions or lines step runs, **Then** it stops and names the command that makes them.

---

### User Story 2 - The film's camera is generated from the reference and checked against it (Priority: P1)

For a film that follows a reference shot by shot, the owner (or Claude) names which reference shot each film shot follows. The studio writes the film's camera from those shots' measurements: push or pull to the measured zoom (a pull starts zoomed in, so the measured ratio is reached), the measured speed curve of that shot, the measured drift in the right direction. A shot whose measurement is known to be wrong (the tracker locked on a moving subject) gets a picture-read override that must carry a written reason. Then three checks compare the film with the reference: numbers per shot (move, zoom, speed curve, drift, and how far each is off), stills of the film beside the reference's frames, and a side-by-side video (reference left, film right, labels).

**Why this priority**: it is the camera work of the whole method. Done by hand, it went wrong three times on ifn-follow (drift reversed, pulls 2 points short, one speed curve for all shots) and once more because a wrong measurement was trusted without looking (the fish swam backwards).

**Independent Test**: on a test film with three shots following three measured reference shots (synthetic measurements), generate the camera, render, measure the film and compare: move matches, zoom within 1 point, speed curve within 0.05 at each quarter, drift in the same direction. The side-by-side and stills commands write their files.

**Acceptance Scenarios**:

1. **Given** a film whose shots each name a reference shot, **When** the camera step runs, **Then** each shot's camera follows that shot's measured move, zoom, speed curve and drift, and the step lists the shots it wrote.
2. **Given** a reference shot marked unreliable by the measurement, or a shot the owner/Claude knows is wrong, **When** an override is given without a reason, **Then** the step refuses; with a reason, the override is used and the reason is kept next to it.
3. **Given** a rendered film, **When** the compare step runs, **Then** it prints per shot the reference's and the film's move, zoom, speed curve and drift with the difference, marks the shots outside tolerance, and writes the same as a file.
4. **Given** a rendered film, **When** the stills step runs for chosen shots and frame counts, **Then** it writes one image per shot with the film's frames beside the reference's frames at the same moments; **When** the side-by-side step runs, **Then** it writes a video of the reference shots (left) and the film (right) with the set name and shot id on each.

---

### User Story 3 - Safe push of a film to the desktop app (Priority: P1)

When a film made in chat is sent to the owner's desktop app, the studio first looks at the app's own copy of the film: notes the owner wrote there, fixes an app "Fix with Claude" job made there. If the app copy has changes the project does not have, the push stops, says which files and notes, and gives the command that brings them into the project first. The push keeps the app's current video as the previous version, copies the new video, the shot list and the film's code, and checks the copied video is identical. It works whether the app runs its core on this machine or in its own WSL distribution.

**Why this priority**: on 2026-12-14 a push overwrote five fixes the owner had made on the app (S7, S8, S15, S21, S22); the fix job's code was gone and had to be redone from the video. The owner's own work must never be lost again.

**Independent Test**: in a test with a fake app store holding a film whose `episode/` file differs from the project's and whose notes were answered after the project's last pull: the push refuses and names the file; after the pull command the push goes through, the old video is kept as previous, and the checksums match.

**Acceptance Scenarios**:

1. **Given** an app copy whose code or notes changed after the last pull or push, **When** the owner pushes, **Then** the push refuses, lists the changed files and the notes fixed or written there, and prints the pull command.
2. **Given** the pull command, **When** it runs, **Then** the app's changed code files come into the project (the project's own older versions are kept as backups), and the app's video is copied as the project's latest video.
3. **Given** no unpulled changes, **When** the owner pushes, **Then** the app's current video becomes the previous version (one kept), the new video, shot list, code and sound layers are copied, and the copied video is checked identical to the source; a mismatch is an error.
4. **Given** the app runs in its own WSL distribution, **When** the owner pushes or pulls, **Then** the same rules apply to that store, found without the owner typing its path.

---

### User Story 4 - Actions land on the narration's words (Priority: P2)

After the film's voice is made, the studio writes, for every shot, the words of the narration with their frame inside the shot. The film declares, per shot, its key actions and the word each one shows (for example S4: "hand" at frame 9). A check reports every key action whose key pose is not within 0–4 frames after its word starts, and every shot whose line names an action with no key action declared.

**Why this priority**: acting timed as a share of the shot was up to 2 seconds off the words (the kitchen stack lifted at frame 62, "hand" at frame 8); it was fixed by hand with a table built ad hoc. Making the table and the check part of the studio keeps it fixed.

**Independent Test**: on a test film with a voice word file and declared key actions, one on time and one 10 frames late: the table lists the word frames per shot; the check passes the first and reports the second with its shot, word, word frame and action frame.

**Acceptance Scenarios**:

1. **Given** a film with its voice words and timeline, **When** the voice step finishes (or the table command runs), **Then** a table of words with their frame inside each shot is written.
2. **Given** declared key actions, **When** the plan check runs, **Then** an action 0–4 frames after its word passes, and one outside that window is reported with shot, word, both frames and the fix ("move the key pose to frame N").
3. **Given** a film that declares no key actions, **When** the check runs, **Then** it reports nothing for this rule (old films are not affected).

---

### User Story 5 - A sound plan suggested from the reference (Priority: P2)

For a film that follows a reference, the studio suggests, per film shot, the sounds the reference uses in that setting: the kinds of sound the two listeners agreed on (and the likely ones, marked), how many per minute, the quiet places, and the caption markers ([music], [crying]…) of that setting, with which of them the local sound library already has and which would need to be made. Claude still places each sound on a visible action; the suggestion says what the reference does, so the plan is not guessed.

**Why this priority**: the first ifn-follow sound plan was chosen from file names without listening to the reference; the owner asked where it came from. The second plan was built from `learn sfx` by hand.

**Independent Test**: on the ifnation-reborn reference with its learned sound and a test film following three of its settings: the suggestion lists per film shot the sound kinds with counts, density, quiet places and markers, and marks which kinds the library has.

**Acceptance Scenarios**:

1. **Given** a reference with learned sound and a film whose shots name reference shots, **When** the suggestion runs, **Then** each film shot gets the sound kinds of all the reference shots of the same setting (sure and likely kept apart), their counts, density per minute, quiet places and markers.
2. **Given** the local sound library, **When** the suggestion runs, **Then** every suggested kind is marked "in the library (name)" or "to make", and the number to make is totalled so the owner can be asked about credits once.
3. **Given** a reference without learned sound, **When** the suggestion runs, **Then** it names the command that learns it.

---

### User Story 6 - The workflow is written where Claude and the owner read it (Priority: P3)

The film-making skill and the owner's guide describe the workflow for "make a film like this video" in its order (learn → write → build → compare → voice → actions on the words → sound → render → push to the app), with the commands of this feature and the lessons that made each step (look at the picture when a measurement is odd, read the lines before acting, place sound on actions, pull from the app before pushing).

**Why this priority**: without it the next film repeats the mistakes; but the commands are useful without it.

**Independent Test**: the guide test passes (no command or link in the guide that does not exist), and the skill section names every command of this feature.

**Acceptance Scenarios**:

1. **Given** the updated skill and guide, **When** the guide check runs, **Then** every command they name exists.

---

### Edge Cases

- Captions in several languages: the reference's spoken language is chosen (from the speech-to-text); if absent, English; the chosen one is printed.
- Automatic captions repeat lines (rolling captions): repeated text is merged so each sentence appears once.
- Caption text and speech-to-text disagree on words: sentences are placed by matching their words in order; a sentence that cannot be placed keeps its caption times and is marked "unaligned".
- A marker inside a sentence (`he [laughter] said`) is kept as a marker at its own time and removed from the sentence text.
- A film shot names a reference shot that has no measurement (too short, a fade): the camera step refuses for that shot and says why; the others are written.
- A reference shot shorter or longer than the film shot: the camera follows the measured zoom and drift over the film shot's length, the speed curve stretched to fit.
- The side-by-side needs the reference video file: if missing, the step names the download command.
- Push when the app is not running: the store is still found and used (files only); when the app is running, the same.
- Push of a film the app does not have yet: no previous version is made; the film is created there.
- Two key actions on the same word, or a word that occurs twice in the line: the action names which occurrence (first by default).
- A film shot that follows no reference shot (an added shot): the camera, compare and sound suggestion skip it and list it as "own shot".

## Requirements *(mandatory)*

### Functional Requirements

**Lines and markers (US1)**
- **FR-001**: The studio MUST fetch a reference video's captions from YouTube without the video itself, preferring the uploader's captions over automatic ones, in the spoken language, and record which kind it got.
- **FR-002**: The studio MUST keep every bracketed marker of the captions with its time, and remove it from the sentence text.
- **FR-003**: The studio MUST place each caption sentence on the speech-to-text word times when they exist, and mark sentences it cannot place.
- **FR-004**: With no captions, the studio MUST say so and build sentences from the speech-to-text words alone.
- **FR-005**: The studio MUST give each reference shot the sentences spoken over it and the markers inside it, written as a file per reference video and readable by the later steps.

**Camera from the reference (US2)**
- **FR-006**: A film MUST be able to name, per shot, the reference set, video and shot it follows.
- **FR-007**: The studio MUST write each such shot's camera from that reference shot's measured move, zoom, speed curve (per quarter) and drift, with a pull starting zoomed in so the measured ratio is reached and the drift direction matching the reference picture.
- **FR-008**: An override of a measurement MUST carry a written reason; without one it is refused.
- **FR-009**: The studio MUST compare a rendered film shot by shot with its reference shots (move, zoom, speed curve, drift, difference, out-of-tolerance mark) and write the result as a file.
- **FR-010**: The studio MUST write stills of film frames beside reference frames at matching moments, and a side-by-side video (reference left, film right, labelled).
- **FR-011**: Generating or comparing MUST draw on the CPU or GPU without disturbing a running GPU render: stills and comparisons use the CPU path; the side-by-side only encodes video.

**Safe push to the app (US3)**
- **FR-012**: Before copying a film to the app's store, the studio MUST detect code files and notes in the app copy that changed after the last pull or push, and refuse when there are any, listing them and printing the pull command.
- **FR-013**: The pull MUST copy the app's changed code files into the project, keeping the project's replaced files as backups, and copy the app's current video as the project's latest video.
- **FR-014**: The push MUST keep the app's current video as the previous version (exactly one), copy the new video, shot list, code and sound layers, and verify the copied video is identical to the source.
- **FR-015**: Push and pull MUST find the store of the app the owner actually uses, including an app whose core runs in its own WSL distribution, and record the time and content of each push/pull so the next comparison has a base.

**Actions on the words (US4)**
- **FR-016**: After the voice is made, the studio MUST write the table of narration words with their frame inside each shot.
- **FR-017**: A film MUST be able to declare per shot its key actions, each with the word (and occurrence) it shows and its key-pose frame.
- **FR-018**: The plan check MUST report each declared key action outside 0–4 frames after its word's start, with shot, word, both frames and the frame to move to; films that declare none are not affected.

**Sound suggestion (US5)**
- **FR-019**: The studio MUST suggest per film shot the sound kinds the reference uses in the same setting (sure and likely apart), their counts and density per minute, quiet places and caption markers.
- **FR-020**: Each suggested kind MUST be marked as present in the local sound library (by name) or to be made, with the total to make.
- **FR-021**: No sound of the commercial library may be sent to any model by these steps (the suggestion reads only the reference's learned results and library names).

**Docs (US6)**
- **FR-022**: The film-making skill and the owner's guide MUST describe the follow-a-reference workflow in order with the commands of this feature.

**General**
- **FR-023**: Every new step MUST run in tests without network, GPU or YouTube (recorded captions, synthetic measurements, a fake app store).
- **FR-024**: Existing films and commands MUST behave as before when they use none of the new declarations.

### Key Entities

- **Captions**: one per reference video; sentences (text, start, end, aligned or not), markers (kind, time), source (uploader/automatic), language.
- **Reference lines**: one per reference video; per reference shot, the sentences and markers in it.
- **Follow map**: in the film; per film shot, the reference set/video/shot it follows, and overrides with reasons.
- **Camera comparison**: per film shot, the reference's and the film's move, zoom, speed curve, drift, differences, out-of-tolerance flags.
- **Shot words**: per film shot, the narration words and their frames in the shot.
- **Key actions**: per film shot, actions with word, occurrence and key-pose frame.
- **Sound suggestion**: per film shot, sound kinds (sure/likely, counts), density, quiet places, markers, library match.
- **Sync record**: per film and app store, the last push/pull time and the checksums of the app copy's code, notes and video at that moment.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the ifnation-reborn reference, the lines step gives at least 90 % of the reference shots used by ifn-follow the same sentences as the hand-made table, without any transcript pasted by hand.
- **SC-002**: Regenerating ifn-follow's camera with the new step matches the hand-tuned one: same move on all 23 shots, zoom within 0.5 points and speed curve within 0.03 per quarter of the current camera.
- **SC-003**: The compare step on the delivered ifn-follow gives the same verdicts as the hand comparison (23/23 moves; the out-of-tolerance shots listed are the same).
- **SC-004**: Replaying the 2026-12-14 incident in a test (app copy with five fixed shots, push from a project without them) ends in a refusal naming the five changed files; no app file is changed.
- **SC-005**: The action-on-word check finds the kitchen case of ifn-follow's earlier version (stack at frame 62, "hand" at 8) and passes the current version.
- **SC-006**: For a new reference, the owner reaches a first side-by-side of a follow film with the studio's commands only, without writing any script.
- **SC-007**: All existing test suites still pass, and every new step's tests run without network or GPU.

## Assumptions

- The reference is a YouTube video already registered in a reference set (`learn fetch`); its shots, camera measurements (`learn camera`), speech-to-text words (`learn transcribe`) and learned sound (`learn sfx`) come from the existing commands.
- Captions are fetched with the same downloader the studio already uses for references; no login. Videos with captions disabled fall back to speech-to-text (US1 scenario 2).
- Acting stays written by Claude or agents following a brief; this feature gives them the lines, the word frames and the check, not an automatic animator.
- The camera generation targets Remotion films (the engine ifn-follow uses); After Effects films keep their own camera points.
- The app's store layout and its notes file are as in the current desktop app; the WSL distribution name is read from the app's configuration or found by looking, not typed.
- Pull replaces project files with the app's versions only when they changed on the app side since the last sync; when both sides changed the same file, the pull keeps both (the project's as a backup) and says so, and Claude merges by hand.
- GPU for learning is spec 066; macOS is out of scope for the WSL part.
