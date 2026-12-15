# Research: 065 Remotion 3D camera

## R1. Keep old films untouched: additive kit folder and scoped kit hash
- **Decision**: all new code goes in `tools/remotion/kit/cam/`, imported by films as `'../../engine/cam'`. It is not re-exported from `kit/index.ts`, and no existing kit file changes. `film.kit_files(doc)` leaves out `cam/**` unless some `episode/*.ts(x)` of the film imports `engine/cam`. `kit_hashes()` uses the same rule, so `_changed_kit_shots` and specs/050 reuse stay exact.
- **Rationale**: `fixer.reuse_plan` draws the whole film when `reuse_key` (which contains the kit hash) changes ("kit or shared code changed"). Today every `.ts(x)` under `kit/` is hashed, so adding any file would force a full re-render of every old film at its next fix: about 3–4 h for `yawn-sleep` or `sneeze-jump`.
- **Alternatives**: (a) a global hash: too costly (above). (b) Hashing only the kit files a film reaches through imports: more exact, but the kit's `index.ts` re-exports everything, so it reaches all files anyway. (c) A copy of the camera in each film: breaks "one shared kit" and the template flow.

## R2. Camera model
- **Decision**: a pinhole camera in meters. `Cam3 = {pos: [x, y, z], yaw, pitch, fov, focus}`, with y up and z forward from the set origin. `project()` gives the screen point, the scale `k` (px per meter at that depth) and the depth `d`. Points with `d < near` (0.25 m) return `null`, so callers hide them (FR-002). Lens and field of view convert with `f_px = 960 / tan(fov/2)`. Depth blur is `blurOf(d, focus, zoom)`, from the cam-test formula `55·zoom^0.8·|1/d − 1/focus|`, capped at 28 px and off unless the shot sets `dof`.
- **Rationale**: the cam-test prototype (`proj`, `camWorld`, `F_PX = 3000`, horizon/ground) was viewed frame by frame and measured: motion 6.63, 0 weak shots. Roll stays out (YAGNI, calm camera).
- **Alternatives**: three.js through `@remotion/three` gives true 3D, but it changes the look and needs 3D assets (out of scope). A 2D zoom of the whole picture is today's camera: flat, measured 3.14.

## R3. Paths: smooth without overshoot
- **Decision**: per-channel monotone cubic Hermite (Fritsch–Carlson tangents) through keys `{t, pos, look | yaw/pitch, fov, focus}`. An `ease` per key (in/out) eases the start and end of a shot. `window(path, t0)` gives a shot its time on a scene path. The aim can be a look-at point, from which yaw and pitch are derived.
- **Rationale**: uniform Catmull-Rom (cam-test) can overshoot between keys, so the camera backs up for a few frames, which breaks SC-008 and the calm rule. A monotone cubic never reverses a channel between two keys.
- **Alternatives**: centripetal Catmull-Rom reduces overshoot but does not guarantee none per channel. Linear keys give sharp corners.

## R4. Getting camera data out (board, checks)
- **Decision**: every 3D-camera shot exposes a pure `probe(t, len, f)` attached to its component (`Shot.probe`). It returns the camera, the cards (position in meters, facing, height), the set outline in meters and the room limits.
  - The `<Id>Cam` board composition calls the probes in the browser for the map, the layout and the camera-height graph.
  - Checks need all frames: a one-frame `<Id>CamData` composition calls every probe for every frame and `console.log`s the JSON in chunks. `render.mjs` gets a job kind `camdata` that renders that still with `onBrowserLog` and writes `out/camera.json`.
- **Rationale**: the episode imports `kit/fonts.ts`, which loads Google fonts at import time, and Remotion runtime modules, so bundling it for plain Node is fragile. The browser path uses the exact bundle that renders the film.
- **Alternatives**: an esbuild Node bundle with stubs for fonts and Remotion (two code paths to keep in step). Parsing shot code in Python (impossible for computed cameras).

## R5. Existing rooms (`makeRoom`) under the 3D camera
- **Decision**: `roomWorld(room, {width})` is the one declaration: the back wall's width in meters, 6 m by default.
  - The home camera follows from the room: principal point = `vp`, back wall at `Db = f_px·width/(x1−x0)`, front at `Db/S`.
  - A camera offset `c` (px at the back wall, i.e. meters × px/m), a forward move `cz` (part of `Db`), and a small turn and tilt are applied by `applyRoomCam` as in `bright-life-cam`:
    - `P' = vp + ((B − vp)·z − c)·m + c` with `m = (1 − cz)/(z − cz)`;
    - `s' = (1 − cz)/(1/s − cz)`;
    - `vp' = vp + c`, so the kit `Box` culling and any line drawn to `vp` match the moved camera;
    - the whole set sits under the back-wall transform `translate(vp − kb·c) scale(kb) translate(−vp)`, `kb = 1/(1 − cz)`.
  - The turn and tilt of a converted room are applied as a pan of `f_px·tan(angle)`, limited to ±10° (the room was painted for a camera facing its back wall; the error is a small keystone).
  - `resetRoom` restores `P, Q, s, vp` at the start of every shot. With the camera at home, `P'` equals `P` exactly (test).
- **Rationale**: proven on `bright-life-cam`: correct parallax, people on the floor, no redraw, motion 3.14 → 4.42.
- **Alternatives**: redraw the sets in meters (hundreds of calls).

## R6. Automatic mode (2D framing → 3D move)
- **Decision**: `autoCam(room, {framing, subject, near, t, len, f})`, from `bright-life-cam`:
  - `u = 1 − (1 − t/len)^1.5`; sideways sweep `c = dir·A·(2u − 1)`; push `cz = min(0.05, 0.09·z_near)·u`;
  - `A = min(130/√zoom, 100/(k·zoom))` with `k = max(1/z_near − 1/z_subject, 1/z_subject − 1, 0.3)`, so the nearest person slides ≤ 200 px against the subject;
  - `dir` makes the near person end away from the subject; when there is no near person, it alternates by shot;
  - a pan keeps the subject where the 2D framing put it;
  - the old 2D drift (`px`, `py`) is turned off and the push of `Move` is kept.
- **Rationale**: measured. The first version without depth scaling slid the street foreground ~900 px and covered the subject; the scaled one passes the motion gate.
- **Alternatives**: a fixed amplitude (fails on deep sets); a random direction (no state allowed, and it can cover the subject).

## R7. People turn with the camera
- **Decision**: `cardPose(cam, at, facing, home?)` returns the screen position, scale, depth, `yaw` and `back`:
  - the relative angle is `α = facing − bearing(camera → person)`; `yaw = clamp(sin α / 1)` in the rig's units (1 = profile);
  - `back = 1` when `|α| > 90°`;
  - the switch point is computed over the shot from the path (pure: the first frame where `|α|` crosses 90°), so it happens once per shot (FR-010, SC-005);
  - in converted rooms the author's `yaw` is kept at the home camera, and the change of bearing is added.
- **Rationale**: the kit rig already draws front, three-quarter, profile (`yaw −1…1`) and back (`back`). The board and checks use the same function.
- **Alternatives**: state-based hysteresis (not allowed); 3D models (out of scope).

## R8. Volume shading and floor shadow
- **Decision**:
  - An SVG filter per light direction (azimuth quantized to 15°, elevation fixed at 40°), defined once by `<VolumeDefs>`. It blurs the person's alpha into a height map (`feGaussianBlur` on `SourceAlpha`), lights it with `feDiffuseLighting` and `feDistantLight`, keeps it inside the silhouette (`feComposite in`), and multiplies it over the drawing at a set strength (default 0.35). The result is a lit side and a shaded side that follow the outline.
  - The floor shadow is an ellipse cast away from the light, scaled by the person's height and the camera.
  - Applied with `<Volume light>` around a person node, only when the 3D camera is on.
  - SC-009 is measured on a test frame: lit half vs shaded half ≥ 12 %. The cost per frame is measured on the proof clip (≤ 1.3× per frame, plan goal).
- **Rationale**: no change to the rig, so old films stay the same. It works for both rigs (the kit `Hero` and the template's ink figures) because it wraps the drawn node.
- **Alternatives**: shading paths drawn inside the rig (edits the shared rig and changes old films); a gradient overlay (does not follow the shape).

## R9. Edge (empty background) check
- **Decision**: the probe gives the coarse rules (camera inside a wall, outside the set's box, beyond a converted room's turn limit). The pixel rule reads frames: from the raw video when it is current, else the first and last frame of each shot through `remotion frames`. It counts pixels within 1 % of the episode's `bg` colour in a 24 px border band. A shot fails when the band is > 1 % bg in any sampled frame (SC-004).
- **Rationale**: sets paint beyond the room box in different ways, so only the pixels tell the truth. The episode `bg` is a known flat colour.
- **Alternatives**: geometry only (misses painted extents).

## R10. Template moved, default on
- **Decision**: edit `my-styles/bright-life/remotion/episode/scene.tsx`:
  - `mk` uses `useCamMode()`; when the mode is on, it calls `autoCam` or follows `sp.path`, uses `cardPose` turns, and wraps people in `<Volume>`;
  - the cafe and street declare `roomWorld(...)`.

  Edit `index.tsx` to `withCam(defineEpisode(...), {auto: true, volume: true, light: …})`. Films opened before keep their own copies, so they are not touched. Turning the camera off is one setting: `auto: false` (or removing `withCam`). Do not use `template save` (it would rebuild previews and `episode.json` from a test film).
- **Rationale**: FR-015 and Clarification 1, with no change to existing films.
- **Alternatives**: copy `bright-life` to a new template name (two near-identical templates to keep).
