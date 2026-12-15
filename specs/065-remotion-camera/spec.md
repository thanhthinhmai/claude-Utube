# Feature Specification: A 3D camera and 3D layout for Remotion films

**Feature Branch**: `065-remotion-camera`

**Created**: 2026-12-12

**Status**: Draft

**Input**: User description: "Bây giờ cần làm gì để có camera 3D, bố cục 3D. Lúc đó chuyển động mới tốt đúng không? … Ok làm đi. Tao cần nhân vật 3D hơn thì sao". The model is the demo "Agent camera + 3D World + Hybrid AI Gen": a still 3D world, characters as flat cards standing in it, one continuous camera path through it, and a review board with three panels (camera path seen from above, 3D layout, finished film). Two test films on this branch already show the gain:
- `films/cam-test`: shots planned around a depth camera (low camera, foreground stalks, crane, orbit, focus by depth): mean motion 4.82 → 6.63, weak shots 2/5 → 0/5.
- `films/bright-life-cam`: the same six shots of the `bright-life` template (cafe → street), only the camera changed (it moves through the room's depth instead of sliding the picture): mean motion 3.14 → 4.42, shot median 2.77 → 3.98, weak shots 1 → 0. It passes the motion gate; the old camera does not.

Lesson from the two tests: the camera alone on finished shots helps (~40 %); shots planned around the camera from the start help about twice as much. So the camera has to be set first, with the blocking, not added at the end.

## Clarifications

### Session 2026-12-12

- Q: When this is done, do new films opened from a template get the 3D camera on by default? → A: Yes. New films opened from a template that has been moved to the 3D camera get the 3D camera and the automatic mode on; one setting turns them off. Old films and films opened earlier stay as they are.
- Q: What does "more 3D characters" cover here (the people stay 2D rigs)? → A: Turning with the camera, a floor shadow, and light and dark sides on the body that follow the set's main light (volume shading), only when the 3D camera is on. Real 3D models stay out.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Shots are filmed by a real camera in a set measured in meters (Priority: P1)

Claude makes a Remotion film. For each scene, it places the set (floor, walls, furniture, outdoor layers) and the people in meters, then gives each shot a camera: where it stands, where it looks, its lens, its focus. Everything is drawn by that camera: near things slide faster than far things, people get bigger as the camera comes closer, the feet stay on the floor, things far from the focus are soft. The sets the studio already has (rooms made with the current room maker) can be filmed this way after one short declaration per room, with no redrawing. For shots that only have a 2D framing (look at a point, zoom), an automatic mode turns the framing into a calm 3D move (sideways and a little forward), sized by the room's depth so the nearest person never slides more than about 200 px past the subject and ends away from it.

**Why this priority**: this is where the motion comes from. Everything else (paths, board, turning) builds on it.

**Independent Test**: the six `bright-life` cafe/street shots, filmed once with the old camera and once with the new one (same acting), measured by the motion meter; and three existing films rendered before and after the change with the new camera off.

**Acceptance Scenarios**:

1. **Given** a set in meters and a camera key (position, aim, lens, focus), **When** the shot is drawn, **Then** every floor point, wall, box and person is placed by that one camera (a person at twice the distance is half the size; their feet touch the floor line).
2. **Given** an existing room from the current room maker, **When** a film switches on the 3D camera for it, **Then** the room's walls, floor, furniture and the things painted on its back wall move with the camera, and the room needs no redrawing.
3. **Given** a shot with only a 2D framing in a film with the automatic mode on, **When** it is drawn, **Then** the camera moves sideways and forward through the room, the subject stays where the 2D framing put it, and the nearest person slides at most about 200 px relative to the subject and ends away from it.
4. **Given** a film that does not switch on the 3D camera, **When** it is rendered after this change, **Then** its frames are the same as before.
5. **Given** a camera that comes closer to a person or wall than the near limit, **When** the frame is drawn, **Then** that thing is hidden, never drawn flipped or blown up.

---

### User Story 2 - The camera path is set first, per scene (Priority: P2)

Before acting is placed, Claude writes one camera path for a scene: a few keys in time (position, aim, lens, focus), joined smoothly. Each shot of the scene is a time window on that path, so cuts inside a scene keep one world and one direction of travel, and a long take can run through several story beats. A shot may still have its own path when the scene needs a separate angle. The path obeys the calm-camera rules: no shake, no jitter, speed changes eased, push in about 10–15 % of the framing per shot unless the path is a dolly through the set.

**Why this priority**: it is the step the demo does first and the one that doubled the motion in `cam-test`; it needs Story 1's camera.

**Independent Test**: a scene of at least five shots cut from one path, checked for smoothness (no direction reversal of the camera between keys, no frame-to-frame jump inside a shot) and for continuity at the cuts.

**Acceptance Scenarios**:

1. **Given** a scene path with keys at t = 0, 4 s and 9 s, **When** shots S1 (0–3 s), S2 (3–6 s), S3 (6–9 s) are cut from it, **Then** each shot shows the camera exactly where the path is at that time, and changing a key changes only the shots whose window it touches.
2. **Given** a path, **When** it is checked, **Then** the camera never reverses direction between two keys, never jumps between two frames of one shot, and never shows outside the set (no empty background at the frame edges).
3. **Given** a change to one scene path, **When** the film is rendered again, **Then** only the shots of that scene are drawn again.

---

### User Story 3 - A review board shows the camera path and the 3D layout (Priority: P2)

For any film using the 3D camera, one command draws a review board, as stills or a video the length of the film, with four panels: the set seen from above with the camera path, the camera's field of view and the people; the 3D layout seen from behind the camera (set, people as cards, the camera and its field of view); the film itself; a time strip with the shots, the camera height over time and the camera numbers (field of view, height, focus, lens, tilt, turn). The user can see where the camera goes and why, before the film is rendered.

**Why this priority**: it is how the user reviews "camera first"; it needs Story 1 (and shows Story 2's paths).

**Independent Test**: the board of the `bright-life` proof clip and of `cam-test`, checked by eye frame by frame against the film panel.

**Acceptance Scenarios**:

1. **Given** a film with the 3D camera, **When** the board is drawn, **Then** each frame of it shows the four panels for that frame of the film, and the map shows the current shot's path solid, the rest of the scene's path faint.
2. **Given** a film without the 3D camera, **When** the board is asked for, **Then** the command says so and draws nothing.

---

### User Story 4 - Characters look more 3D as the camera moves round them (Priority: P3)

The people stay the studio's 2D characters, but they turn with the camera: each person has a facing in the set, and the angle the camera sees them from picks their drawn angle (front, three-quarter, profile, back), changing smoothly as the camera moves. Each person throws a soft shadow on the floor from the set's main light, and their head, body and limbs get a lit side and a shaded side from that light, so they read as round, not flat. Because the people are flat cards, the camera may move round a visible person by at most about 30° within one shot; larger orbits are reported.

**Why this priority**: it adds to the 3D feel once the camera moves; the film works without it.

**Independent Test**: a shot where the camera orbits 30° round a standing person, checked frame by frame for the angle change and for flips; a path orbiting 45° is reported by the check.

**Acceptance Scenarios**:

1. **Given** a person facing the camera and a camera that orbits 30° to their right, **When** the shot plays, **Then** their drawn angle turns gradually toward three-quarter, with no single-frame jump.
2. **Given** the camera crosses the point where a person switches between front and back, **When** the shot plays, **Then** the switch happens once (no flicker back and forth).
3. **Given** a shot whose camera orbits a visible person by more than 30°, **When** the film is checked, **Then** the check names the shot, the person and the angle.
4. **Given** a set whose main light comes from screen-left, **When** a person is drawn, **Then** the left side of their head and body is lighter than the right side, and their shadow falls to the right on the floor; with the 3D camera off, the person is drawn exactly as before.

### Edge Cases

- The camera key puts the camera inside a wall or behind the set's back wall: the check reports the shot and key; the frame never shows the inside-out set.
- A person or prop is behind the camera or closer than the near limit: hidden for those frames (a person passing the lens is a wipe, as in `cam-test`).
- A crane up or a low camera looking up past the top of the set: the set shows a ceiling or sky there, or the check reports the empty area.
- Things painted at fixed screen points in an old room (a window, a monitor on the back wall) must stay on their wall; screen-space overlays (titles, chips, labels, flashes) stay in screen space.
- A converted old room filmed with a turn of the camera: these rooms were drawn for a camera facing the back wall, so the turn they accept is small (see Assumptions); a larger turn is reported.
- Shots that use one path are changed together: a scene path change marks all its shots as changed, and only them.
- A 2D-only film or shot (inserts, phones, schematics, title cards) is never touched by the automatic mode.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The shared kit MUST offer a camera described by position (meters), turn and tilt, lens (field of view) and focus distance, which places any point of the set on the 1920×1080 frame.
- **FR-002**: Points behind the camera or nearer than a near limit MUST be hidden, not drawn mirrored or stretched.
- **FR-003**: A set MUST be describable in meters: floor, walls, ceiling, boxes for furniture, outdoor layers at given distances, one main light direction.
- **FR-004**: A room made with the current room maker MUST be usable by the 3D camera after one declaration per room, with its walls, floor, furniture and back-wall paintings moving with the camera, and with no redrawing.
- **FR-005**: People and props MUST stand at a floor point in meters; their size, place and drawing order MUST follow the camera.
- **FR-006**: Depth of field MUST blur by distance from the focus, with a cap, and be off unless the shot asks for it.
- **FR-007**: An automatic mode, switched on per film (on by default for new films opened from a template moved to the 3D camera, see FR-015), MUST turn a shot's 2D framing into a 3D move (sideways and forward, eased) that keeps the subject's framing, scales the move by the room's depth (nearest person ≤ ~200 px against the subject over the shot, push-in growth of the nearest thing ≤ ~10 %) and lets the near person end away from the subject. It MUST leave flat shots alone.
- **FR-008**: A scene MUST be able to carry one camera path (keys joined smoothly, without overshoot), and each shot MUST be able to take a time window on it or its own path.
- **FR-009**: A camera check MUST report, per shot: a camera inside a wall or outside the set, empty background at the frame edges, a direction reversal between two keys, a jump between frames, an orbit of more than 30° round a visible person, and a converted room turned beyond its limit.
- **FR-010**: People MUST turn with the camera: their drawn angle follows the angle between the camera and their facing, smoothly, with a single switch between front and back.
- **FR-011**: Each person MUST be able to throw a floor shadow from the set's main light.
- **FR-011a**: When the 3D camera is on, each person MUST get a lit side and a shaded side on head, body and limbs from the set's main light (volume shading), following the light as the person turns; with the 3D camera off, people are drawn as before.
- **FR-012**: One command MUST draw the four-panel review board (map with path, field of view and people; 3D layout; film; time strip with camera height and numbers) as stills or video, for any film using the 3D camera.
- **FR-013**: Films and templates that do not switch on the 3D camera MUST render the same frames as before; the existing camera and room functions keep their behaviour.
- **FR-014**: Change detection MUST keep working per shot: a change to a scene path or set marks exactly the shots that use it.
- **FR-015**: The `bright-life` template MUST offer its cafe and street to the 3D camera, and the proof clip (the six cafe/street shots) MUST be made both ways for comparison. A template moved to the 3D camera MUST open new films with the 3D camera and the automatic mode on; one setting in the film turns them off. Films opened before keep their camera.
- **FR-016**: The film-making guide (skill and the Remotion how-to page) MUST describe the camera-first order: set and people in meters → camera path → board review → acting → render.

### Key Entities

- **Camera**: position, turn, tilt, lens, focus at one moment.
- **Camera path**: the keys of a scene or shot in time, and the smooth line through them; a shot is a time window on it.
- **World set**: floor, walls, ceiling, boxes, outdoor layers in meters, one main light; or an old room with its one-line declaration.
- **Card**: a person or prop standing at a floor point with a facing; drawn by the camera, turned by the camera angle.
- **Review board**: four panels per frame of the film.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: On the `bright-life` proof clip (same shots and acting), the 3D camera version passes all four motion thresholds (mean > 4, still frames ≤ 2 %, shot median ≥ 3, weak shots ≤ 5 %) and its mean motion is at least 30 % above the old camera version.
- **SC-002**: A scene of at least five shots planned camera-first reaches a mean motion of at least 6 with no weak shot.
- **SC-003**: Three existing Remotion films not using the 3D camera render with a mean pixel difference of at most 0.5 (on 0–255) on 10 sampled frames each, compared with before the change.
- **SC-004**: In the proof clip and the camera-first scene, 0 frames show empty background at the frame edges, and every standing person's feet are within 3 px of their floor point.
- **SC-005**: In a 30° orbit round a person, the drawn angle changes by at most 0.1 of a quarter turn per frame and switches between front and back at most once.
- **SC-006**: The review board of a 20 s film is drawn in at most 3 minutes, and for every frame its film panel differs from the film frame scaled to the panel by a mean of at most 2 (on 0–255).
- **SC-007**: Making an existing room usable by the 3D camera takes one declaration line per room; switching the automatic mode on for a film takes one setting.
- **SC-008**: In a shot, the camera's frame-to-frame movement shows 0 direction reversals that are not at a key.
- **SC-009**: With the main light from one side, the mean brightness of a person's lit half is at least 12 % above their shaded half (head and torso), and with the 3D camera off the person's pixels are unchanged (mean difference ≤ 0.5 on 0–255).
- **SC-010**: A new film opened from the moved `bright-life` template builds with the 3D camera on and no extra setting.

## Assumptions

- The people stay the studio's 2D rigs (cards), with turning, floor shadow and volume shading. Real 3D character models are a later, separate feature.
- No AI-generated video or images are used, including the "bridge" shots of the demo (constitution VII).
- After Effects and Blender films are not touched.
- Old rooms were drawn for a camera facing their back wall; converted rooms accept moves sideways, forward and up/down freely, but only a small turn (about ±10°). Sets described in meters from the start accept any turn.
- The calm-camera rules of the studio stay: no shake or jitter; "more dynamic" means a slightly bigger push, a dolly through the set, light moving in the world and rhythmic acting.
- Rendering stays on the GPU; the Remotion version does not change.
- The two test films (`cam-test`, `bright-life-cam`) are the starting evidence; the proof clip reuses `bright-life-cam`'s six shots and the original film's sound.
