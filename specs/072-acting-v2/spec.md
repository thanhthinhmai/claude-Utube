# Feature Specification: Acting v2 for the Remotion characters (072)

**Feature Branch**: `072-acting-v2` · **Created**: 2026-12-17 · **Status**: Draft · **Level**: Full
**Input**: The owner reviewed coin-flip master 2 in 8 parts: "Chuyển động kém, cử chỉ khuôn mặt, hành động vẫn rất kém." Then: "Ok bây giờ mày làm nhưng test thử với p1" — build acting v2 for the shared character kit and prove it on part 1 of coin-flip (C01–C02, 0:00–1:59) before it touches the whole film.

## Findings (2026-12-17, coin-flip master 2 vs ifnation-reborn v01)
- **Face**: 9 fixed expressions; a change jumps through a 2-frame blink. Mouths never move while words are heard. No brow motion of their own, no eye darts, no in-between faces. Median 2 face keys per shot.
- **Body**: about 1 animated curve per shot. Characters stand frozen apart from the shot's one main action. No breathing, no head or hand motion with speech, no weight shifts. Main actions start and stop without wind-up, overshoot or settle.
- **The checks could not see it**: every acting check so far was made on still frames. The pixel motion gate gives similar numbers for both films (ours: mean 1.81, still 8.7 %, shot median 1.17; reference: 2.39 / 18.6 % / 1.10), so it cannot tell good acting from poor.
- **Where it lives**: every character in coin-flip (and the whatif-classic template) is drawn through the one shared kit character, so a change there reaches every shot without rewriting shots.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Faces that talk and think (Priority: P1)
When a character is heard speaking, its mouth moves with the words and rests in the pauses. While a character listens or reacts, its brows and eyes move. Its gaze shifts now and then, and it blinks at natural intervals. A change of expression passes through in-between shapes instead of jumping.

**Why this priority**: the owner named facial gestures first. The face is the largest gap: zero mouth motion against a voiced film.

**Independent Test**: re-render a few speaking shots of part 1 and play them. The mouth opens on words and closes in pauses, and brows and eyes move. Count face changes per second against the same count on the reference.

**Acceptance Scenarios**:
1. **Given** a shot where a character speaks (a speech bubble, or a line the reference treats as spoken on screen), **When** a word is heard, **Then** that character's mouth is open within 2 frames of the word's start, and it is closed within 4 frames after a pause of 0.3 s or more begins.
2. **Given** a shot with one or two face keys, **When** it plays, **Then** the face also moves between them: blinks every 2–6 s, small eye darts, and brows that rise on emphasis words. The keyed expression still dominates.
3. **Given** two consecutive face keys, **When** the face changes, **Then** at least 3 in-between frames are drawn (no single-frame pop). A deliberate snap (shock) may stay a snap when the shot asks for it.

---

### User Story 2 - Bodies that live and actions with weight (Priority: P1)
Every visible character keeps small life motion on its own: breathing, small weight shifts, and head nods and hand beats while speaking. Main actions, those anchored to words by the film's keys, get a wind-up before, overshoot past the target and a settle after. All of this is on without rewriting shots.

**Why this priority**: the owner named motion and action. Together with US1 it is the MVP of acting v2.

**Independent Test**: play part 1 and run the stillness count. No visible character holds perfectly still for more than 1 s. Each keyed action shows wind-up, overshoot and settle in a frame strip.

**Acceptance Scenarios**:
1. **Given** a character on screen with no keyed action for a while, **When** 1 s passes, **Then** some part of it has moved (breath, sway, head, hand), and the motion stays small enough not to read as a new action.
2. **Given** a keyed main action (a flip, a throw, a point), **When** it plays, **Then** it has a wind-up of at least 3 frames in the opposite direction, an overshoot past the end pose and a settle back within 4–10 frames. Its peak frame stays where the key put it (0–4 frames after its word).
3. **Given** a speaking character, **When** emphasis words fall, **Then** a head nod or hand beat lands on at least half of them.
4. **Given** a shot that sets a pose part explicitly (a held prop, a seated pose, crossed arms), **When** the automatic layer runs, **Then** the explicit part is kept: held items stay in hand, seated legs stay seated, and feet stay on their ground line.

---

### User Story 3 - Review the acting in motion, next to the reference (Priority: P2)
Before showing a film, Claude and the owner review the acting in motion, not on stills. Each part gets a side-by-side clip (ours | a reference shot doing the same job) and a flipbook strip for each keyed action. A number gives face, mouth and pose changes per second for ours and for the reference.

**Why this priority**: the acting gap slipped through because every check was on stills. Without this step the next film can slip the same way.

**Independent Test**: run the review on part 1. It produces the side-by-side clip and the per-second numbers for both films, and the numbers move the right way between master 2 and the acting-v2 build.

**Acceptance Scenarios**:
1. **Given** a rendered stretch of a film, **When** the review runs, **Then** it writes a side-by-side video with the reference shot chosen for each of our shots, a flipbook image for each keyed action, and a table of face, mouth and pose changes per second (ours, reference, ratio).
2. **Given** the review table, **When** a shot's rate is below half the reference rate, **Then** it is flagged with the shot id and time.
3. **Given** the film workflow (skill and template workflow), **When** a Remotion character film reaches the draft, **Then** this review is a listed step before master, next to the existing still-frame checks.

---

### User Story 4 - Prove it on part 1, then the owner decides (Priority: P1)
Re-render only coin-flip part 1 (C01–C02, 0–118.67 s, S1–S60) with acting v2, on the GPU, with the same voice and sound. Deliver three clips: before (master 2), after, and after next to the reference. The owner approves before acting v2 is applied to the whole film.

**Why this priority**: the owner asked for exactly this ("test thử với p1").

**Independent Test**: the three clips exist and play. Part 1 timing matches master 2 to the frame (same cuts, same audio).

**Acceptance Scenarios**:
1. **Given** acting v2 built, **When** part 1 is rendered, **Then** only S1–S60 are drawn again, the cut times equal master 2's, and the audio is the master 2 audio of that stretch.
2. **Given** the clips are sent, **When** the owner has not approved, **Then** nothing else in coin-flip changes, no master is replaced and nothing goes to the app.

### Edge Cases
- A character seen from behind (no face): no mouth or eye motion; body life only.
- Crowds and background extras: lighter life motion with different timing per person, so the crowd does not breathe in unison.
- A character in profile: the mouth and brows follow the profile face drawing.
- A character asleep, dizzy or frozen on purpose (the shot says so): life motion follows the state (slow breath only) or is off for that character.
- Very small characters (far in the frame): face detail is skipped below a size where it cannot be read. Body life stays.
- Two speakers in one shot: each mouth moves only on its own words.
- Same seed, same frame: a frame renders the same every time (fix and splice must match frame for frame).
- A film that turns acting v2 off: its frames are exactly as before.

## Requirements *(mandatory)*

### Functional Requirements
- **FR-001 (mouth)**: The shared character MUST move its mouth from the film's word timings for the character marked as speaking in that stretch. At least 3 mouth openings are drawn (closed, half, open). Openings follow word starts and loudness, and the mouth closes in pauses of 0.3 s or more.
- **FR-002 (who speaks)**: A shot MUST be able to say which character speaks over which words. Without a mark, the rule learned from the reference applies (FR-012), and speech bubbles count as spoken by their character.
- **FR-003 (face life)**: The face MUST add blinks (every 2–6 s, varied), eye darts, and brow motion on emphasis words on top of the keyed expression, without changing which expression reads.
- **FR-004 (face blends)**: Changes between expressions MUST pass through in-between shapes over at least 3 frames by default, with a per-key option to snap.
- **FR-005 (body life)**: Every visible character MUST get automatic life motion: breathing, small weight shifts, and a head and hand beat on speech emphasis. Amounts MUST be scaled so they never read as a new action, and timing MUST vary per character from a fixed seed.
- **FR-006 (action shape)**: Keyed main actions MUST get wind-up, overshoot and settle automatically, keeping the keyed peak frame in place.
- **FR-007 (explicit wins)**: Any pose part a shot sets explicitly (held items, seated legs, crossed arms, walk legs, ground contact) MUST win over the automatic layer.
- **FR-008 (switch)**: Acting v2 MUST be a film-level switch. New films and films made from templates have it on. Films without the switch, which is every film existing today, draw exactly as before. coin-flip turns it on for the test.
- **FR-009 (determinism)**: Every frame MUST be a pure function of the frame number and the film's data, with no randomness between renders.
- **FR-010 (review)**: The studio MUST offer a review of a film stretch that writes: (a) a side-by-side video of ours next to the reference shot chosen for each shot; (b) a flipbook image per keyed action; (c) per-shot face, mouth and pose changes per second for ours and for the reference, flagging shots below half the reference.
- **FR-011 (workflow)**: The film-make skill and the whatif-classic workflow MUST list the motion review as a step after the draft, before the master.
- **FR-012 (learn from the reference)**: The face, mouth and pose change rates, and when on-screen mouths move during narration, MUST be measured on the reference set (ifnation-reborn) with the same counting as FR-010. The defaults of FR-001–FR-005 MUST be tuned to those numbers, with the measurements stored as evidence.
- **FR-013 (part-1 test)**: Part 1 of coin-flip (S1–S60) MUST be re-rendered with acting v2 on the GPU only. Cuts and audio match master 2. The before, after and side-by-side clips go to the owner. Nothing more is applied until the owner approves.

### Key Entities
- **Speech track**: for a shot, which character speaks which words (from word timings, bubbles and marks).
- **Acting layer**: the automatic motion added per character and frame (mouth, blinks, eyes, brows, breath, weight, beats, action shaping), driven by the seed and the speech track.
- **Acting rate**: face, mouth and pose changes per second, per shot, measured the same way on our renders and on the reference.
- **Motion review**: the side-by-side clip, the flipbooks and the rate table for one stretch of a film.

## Success Criteria *(mandatory)*

### Measurable Outcomes
- **SC-001**: On part 1 after acting v2, the face and mouth changes per second in shots with a visible face are at least 70 % of the reference rate (master 2 baseline to be measured first; expected far below).
- **SC-002**: In part 1, 100 % of spoken words with a visible speaking character show the mouth open within 2 frames of the word start. 0 frames show an open mouth on a silent character outside its own words.
- **SC-003**: In part 1, no visible character (larger than the face-detail size) stays fully still for more than 1.0 s, except characters whose shot marks them asleep, frozen or dizzy.
- **SC-004**: At least 90 % of keyed main actions in part 1 show wind-up (≥ 3 frames), overshoot and settle in their flipbook, with the peak 0–4 frames after the key word.
- **SC-005**: A film without the switch renders frames identical to before (pixel-equal on sampled frames of an existing film).
- **SC-006**: Part 1 re-render keeps every cut on the same frame as master 2 and takes no more than 1.3× the time the same frames took before.
- **SC-007**: All 5 test suites the owner runs before a PR pass, plus the Remotion suite.
- **SC-008**: The owner watches the before, after and reference clips of part 1 and approves (or returns notes) before anything is applied to the rest of coin-flip.

## Assumptions
- **Who speaks**: in What If, most words are voice-over narration. By default a mouth moves only for bubbles and marked speakers. If the reference measurement (FR-012) shows on-screen mouths moving during narration in certain kinds of shots, that rule becomes the default.
- The reference for rates and side-by-side is ifnation-reborn (v01 and the other measured videos), the set coin-flip already follows.
- No new voice, music or sound: no ElevenLabs credits. Part 1 reuses master 2 audio.
- Renders are on the GPU only, launched detached, never wrapped in a timeout. A software fallback stops and asks.
- The AE and Blender engines are out of scope. Only the Remotion shared character changes.
- The whole-film application of coin-flip, any master replacement and any app push are out of scope until the owner approves part 1.
- Template films (whatif-classic) get the switch on when the template is next saved, which happens only with the owner's approval. The template folder is not touched in this feature.
