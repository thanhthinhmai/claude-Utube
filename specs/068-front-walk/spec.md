# Feature Specification: Front-facing walk (068)

**Feature Branch**: `068-front-walk` · **Created**: 2026-12-15 · **Status**: Draft · **Level**: Light
**Input**: "trước khi làm video dài tao muốn mày fix cho các nhân vật có dáng đi tốt hơn" — compare the walk of the reference (ifnation-reborn) with ours and fix it.

## Findings (2026-12-15, 30 consecutive frames, reference S114/S093/S063 vs ifn-follow S15/S11)
- Reference: characters walk facing the camera (even when moving sideways); feet never cross, always at least hip width; a step = one leg tilts out (an A), the other stays straight, then the other side; legs straight, no knee lift, feet stay on the ground; about 10 frames a step; torso upright, small sway toward the standing leg; arms do their own action (wave, point, airplane), not a swing with the legs.
- Ours: legs cross into an X (both legs turned the same way, `legL.a` and `legR.a` + 9·sin), knees lift 34°, feet stack in the middle; the kit has only a profile walk (`walkPose`), so each film writes its own front walk.

## User Scenarios & Testing

### User Story 1 - A front walk like the reference (Priority: P1)
A film shot with a character walking (toward the camera, away, or sideways while facing us) uses one kit walk that looks like the reference: A-shaped alternating legs, never crossed, no knee lift, ~10 frames a step, small sway, smooth stop.

**Independent Test**: sample the walk every frame for 2 s: the feet never cross the hip line, legs stay straight, and the step period is 10 frames; on ifn-follow the walking shots' frame strips read like the reference strips.

**Acceptance Scenarios**:
1. **Given** a character using the kit front walk, **When** any frame is drawn, **Then** the left foot is left of the right foot by at least the hip width (scaled).
2. **Given** the walk slowing to a stop, **When** speed goes to 0, **Then** legs ease to a planted stance without a pop.
3. **Given** an old film that does not use the front walk, **When** it renders, **Then** its frames are identical (kit hash may change; pictures do not).

### Edge Cases
- Character seen from behind (`back`): same legs (mirror-safe: uses facing).
- Facing −1: outward stays outward.
- Arms busy with an action: the walk sets no arm angles.

## Requirements
- **FR-001**: The kit MUST offer a front walk (`frontWalk`) giving leg angles, a small hip sway and torso tilt for a frame, a walk speed 0..1 and a step period (default 10 frames a step), with legs straight and the feet never crossing.
- **FR-002**: The kit MUST offer a check (`feetCrossed(pose)`) that tells whether a pose's feet cross, used in tests and films.
- **FR-003**: ifn-follow's walking shots MUST use the front walk; the changed shots are re-rendered on the GPU and compared with the reference frames.
- **FR-004**: Films not using it MUST draw the same pictures as before.
- **FR-005** (added 2026-12-15 at the user's request): the standing pose follows the reference too: straight legs about a foot apart, shoes pointing outward when facing the camera (`standFront`, opt-in `Pose.toes`); bent knees, deliberate wide stances and profile poses keep their legs. Without `toes` the rig draws exactly as before.

## Success Criteria
- **SC-001**: 0 crossed frames over 600 sampled frames of the front walk (both facings, speeds 0..1).
- **SC-002**: The walking shots of ifn-follow have no frame with crossed feet (checked with `feetCrossed` on the shots' poses), and their strips beside the reference read the same way (owner looks).
- **SC-003**: All Remotion tests pass; old films' frames unchanged.

## Assumptions
- Profile walks (`walkPose`) stay as they are (the reference hardly uses them).
- Detecting crossed legs from rendered video is out of scope: poses are checked in code (tests and an opt-in dev check), not from pixels.
