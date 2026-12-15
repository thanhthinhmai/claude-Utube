# Data model: 065 Remotion 3D camera

All units are meters and degrees unless written as px. The screen is 1920×1080. Axes: x to the right, y up, z away from the default camera. Everything is a pure function of the frame.

## Cam3 (one camera at one frame)
| Field | Type | Rule |
|---|---|---|
| pos | [x, y, z] | inside the set's box (check `cam_inside_wall`) |
| yaw | deg | turn; converted rooms: ±10° (`cam_room_turn`) |
| pitch | deg | tilt, −60…60 |
| fov | deg | horizontal field of view 15–90; `f_px = 960/tan(fov/2)` |
| focus | m | > 0.3; depth blur only when the shot sets `dof` |
| dof | number? | blur strength; absent = no blur |

## CamKey / CamPath
| Field | Type | Rule |
|---|---|---|
| t | frame (scene time) | strictly increasing |
| pos | [x, y, z] | |
| look | [x, y, z]? or yaw/pitch | the aim; yaw and pitch are derived from the look-at point |
| fov, focus | | optional per key; held from the last key |
| ease | 'in' \| 'out' \| 'both'? | eases the speed at this key |

A path is `CamKey[]` joined by a per-channel monotone cubic: it never reverses between keys. A shot window is `{path, t0}`: shot time `t` reads the path at `t0 + t`.

## RoomWorld (an old room declared for the camera)
| Field | Type | Rule |
|---|---|---|
| room | Room (makeRoom) | |
| width | m | back wall width, default 6 |
| derived | Db, depthM, pxPerM, home Cam3 | from vp, back, S and width |
| turnMax | deg | 10 |

State while a shot renders: the room's `P, Q, s, vp` are replaced by `applyRoomCam`. `resetRoom` brings the originals back at the next shot start, and they are byte-equal at the home camera.

## WorldSet (a set made in meters)
- `Ground {y, color, extent}`, `Wall {a, b, h, fill, children?}` (children are affine-mapped onto the wall), `Box3 {min, max, faces colors}` (visible faces chosen by facing the camera), `Billboard {at, w, h, node}` (flats, trees, crowds, people cards), `SkyBand {stops}`.
- `light {az, el, color}`: one main light for the shadows and the volume.

## Card (a person or prop standing in the set)
| Field | Type | Rule |
|---|---|---|
| at | [x, z] or room [u, w] | the feet on the floor |
| facing | deg | world direction the person faces; in rooms, derived from the author's `yaw` at the home camera |
| h | m | standing height (default 1.6, child 1.1) |
| → pose | screen x, feet y, scale, depth, yaw (−1…1), back (0/1) | `cardPose`, with one front/back switch per shot |

## CamMode (per film, in `index.tsx`)
`withCam(def, {auto?: boolean = true, volume?: boolean = true, light?: {az, el}, board?: boolean = true})`. When it is absent, nothing changes (old films).

## Probe (per shot, per frame)
`{cam: Cam3, set: {kind: 'room' | 'world', box: [min, max], walls?}, cards: [{id, at, facing, h, yaw, back}], subject?: index, path?: {keys, t0}, room?: {name, turn}}`. It is attached as `Shot.probe(t, len, f)`; shots without a 3D camera have none.

## camera.json (out/, export of all probes; see contracts/camera-json.md)
`{film, fps, total, frames: [{f, shot, cam, cards, set}], shots: {S1: {first, len, room, path}}}`

## Check result (.check/camera.json)
`{ok, rules: [{rule, shot, at_frame, detail}], frames_checked, edge: {shot: band_pct}}`. Rules:
- `cam_inside_wall`, `cam_edge_empty`, `cam_reverse`, `cam_jump`, `cam_orbit` (> 30° round a visible card), `cam_room_turn` (> 10°), `card_flip` (more than one front/back switch);
- each rule in the result carries its shot and frame.
