# Camera craft: the one-take rail standard (065 research, part 2)

Date: 2026-12-12. Branch `065-remotion-camera`.

**Why this note exists.** On 2026-12-12 the user compared the branch's camera and board with the reference demo, "Cây tre trăm đốt" (Agent camera + 3D world, https://www.facebook.com/share/v/1AXWEWdHBQ/). The verdict was that the way our camera moves and the way our board draws its lines were not right. This note records three things:
- what the demo does, measured frame by frame;
- what film-craft writing and tool manuals say about each technique the demo uses;
- the rules our Remotion kit must follow to match it.

It extends `research.md`. R1–R10 stay valid for the camera model, the rooms, the cards, the volume shading and the edge check.

**How it was made.**
- The demo was measured from its 1080p download (61.6 s, 30 fps): panel crops, the cursor on its time strip, frame differences of its film panel, and a frame-by-frame look at every join.
- Seven research agents (Opus) opened about 90 pages, some of them only navigation pages. Three pages could not be read (§9).
- No paid service was called.

**Tags.**
- **M**: measured on the demo.
- **S**: stated by a source, which is named.
- **I**: our inference. Numbers tagged I are starting values to test, not findings.

## 1. The standard in ten lines

1. **Takes.** A film is a few takes. Each take is one continuous camera move on a rail, a segment of a "fake oner". (M, S)
2. **Beats.** Inside a take, the timeline's shots are beats: consecutive slices of the same move, with no cut and no easing at their borders. (M; S Cinemachine: shots as consecutive slices with matched velocity)
3. **Hidden cuts.** Sometimes a take must break inside, for a jump in time or place. Then the cut is hidden: the rail passes behind a set object that fills the whole frame for a few frames, and the cut falls inside that cover. (M: 2 cuts, 3 fully covered frames each; S)
4. **Bridges.** Takes are joined by bridges: one continuous move from the last frame of a take to the first frame of the next. A bridge either pushes in to a close acting beat and pulls out again, or ends on an object crossing the lens. (M) The demo generated its bridges with Veo; we render ours. (I)
5. **Act changes.** A new act starts on a matched natural wipe: the outgoing part ends on a near object filling the frame, and the incoming take opens covered by a similar one. (M, S)
6. **No hard cuts.** The demo has no visible hard cut. (M)
7. **Camera first.** The camera is set before the acting. Each beat is a key pose the camera must reach, and the actors' beats are the camera's beats. (S Deakins; M)
8. **Cards.** People stay flat cards turned towards the camera. Parallax comes from real depth gaps and camera travel, never from zoom, and the camera never orbits a near card far. (S 2.5D, 80.lv, UT; R7)
9. **The board** draws:
   - the whole planned rail, dim from the first frame, one colour per take, with the travelled part bright;
   - bridges dashed and hidden cuts as dots;
   - the world on the map, and each person as a dot with a facing tick;
   - a beat strip and a camera-height curve under the map;
   - the 3D layout with the frustum and the cards;
   - the film itself. (M, S)
10. **Checks.** A cut inside a take must be fully covered, the camera must not jump at a beat border, and every bridge must start and end exactly on its takes' frames. (I)

## 2. Terms

| Term | Meaning in this note | Source |
|---|---|---|
| Long take, oner | One shot that runs a long time without a cut. | S Wedio, NFS |
| Fake oner, stitched long take | Takes joined by hidden cuts so they read as one shot. "A fake long take has embedded hidden cuts" (Wedio). 1917 is "30 shots" (NFS 2025). | S |
| Take | One continuous rail move in our renderer. The demo labels it "Ray one-take" with a letter: TAKE A. | M |
| Beat | A timeline shot inside a take: a story step with its own key camera pose, not a cut. In the demo, S01–S07 are the beats of take A. | M; S Deakins: "The beats that the actors were hitting were the beats that the camera was doing." |
| Hidden cut, invisible cut | A cut placed where it cannot be seen: under full-frame cover, inside a whip-pan blur, or in a blackout. | S Videomaker, StudioBinder |
| Natural wipe, foreground wipe, wiper | An object in the scene passes close to the lens and fills the frame, and the cut happens while it covers. Bruno calls these objects "wipers". | S Videomaker, HowToFilmSchool |
| Body-crossing | A natural wipe where the wiper is a person crossing the lens. | S NFS oner-with-cuts |
| Matched wipe | Outgoing and incoming wipers that match in colour, brightness, shape, size and direction. | S Bruno, HowToFilmSchool |
| Whip pan | A pan fast enough to blur. Both sides pan the same way at about the same speed, and the cut hides in the blur. | S Videomaker |
| Blackout, push-in to dark | The camera pushes into a dark surface until the frame is dark, cuts, then comes out. Examples: Rope's dark jacket, 1917's bunker. | S NFS, Videomaker |
| Texas switch | A swap, such as actor to stunt double, hidden as the subject passes behind something. | S NFS |
| Rail, dolly track, spline dolly | The path the camera rides. Only the position along it is animated. | S Cinemachine |
| Arc length | Distance travelled along the rail. Moving by arc length gives an even speed. | S Cinemachine "Distance" units; I |
| Look-at target | A point the camera aims at, keyed along the rail. | S Cinemachine Spline Dolly LookAt Targets |
| isCut | A per-frame flag that says this frame starts a new cut, with no blend. | S Cinemachine Camera Cut Event |
| Bridging shot, bridge | A shot that repairs a jump in time or place between two moments. "Bridging shots add a shot"; a match cut works "through the edit itself". | S NFS, HowToFilmSchool, StudioBinder |
| Cutaway | Leaves the main action and comes back. A bridge moves on instead. | S StudioBinder; I |
| First-and-last-frame generation | A video model makes the in-between of two given frames (Veo "Frames to Video", `lastFrame`). | S Google |
| Previs | Shots planned in 3D before shooting. The models can be grey shapes. | S Wikipedia |
| Pitchvis, storyvis | Pitchvis: proxy scenes made to sell a project. Storyvis: 3D used to craft the story. | S VES Handbook (VFX Voice) |
| Techvis | Planned camera and rig moves turned into "executable production data". It is drawn as a bird's-eye view with camera and cast positions. No page gives a formal definition. | S Halon, The Third Floor |
| Postvis | Temporary animation and effects added to the cut while shooting goes on. No page gives a formal definition. | S Halon, Wikipedia |
| Overhead, schematic | A bird's-eye drawing of the set, with numbered camera setups and their moves. Deakins used a schematic of every set showing the camera "relative to the actors and the action", printed with key stills. | S UT, Deakins |
| 2.5D, multiplane, card, billboard | 2D pictures placed and moved in 3D space. Parallax comes from layers moving relative to each other. A billboard is turned to face the camera. | S Wikipedia 2.5D, 80.lv |

## 3. The demo, measured

### 3.1 Structure

Times are in seconds, read from the panel headers and the time-strip cursor (± 0.03 s).

| Act | Part | Beats and bridges | Length |
|---|---|---|---|
| 1 | Take 1 | O01 0–2.98 · O01b –4.18 · O02 –5.40 | 5.40 |
| 1 | Bridges | B0a 5.40–8.12 · B0b –11.41 | 6.01 |
| 1 | Take G | O03 11.41–15.31 · O04 –17.20 (crane up to ~4.8 m) · O05 –18.63 | 7.22 |
| 1 | Bridges | B0c 18.63–21.52 · B0d –24.07 | 5.44 |
| 2 | Take A | S01 24.09–27.57 · S02 –29.57 · S03 –31.59 · S04 –33.09 · S05 –34.34 · S06 –35.76 · S07 –37.31 | 13.22 |
| 2 | Bridges | B1 37.33–41.76 · B2 –45.00 | 7.67 |
| 2 | Take C | S11 45.00–48.26 · S12 –51.24 (crane up to ~9 m) | 6.24 |
| 2 | Bridge | B3 51.24–55.81 | 4.57 |
| 2 | Take E | S14 55.81–58.79 · S15 –60.29 · S16 –61.6 | 5.79 |

- **Takes:** 5 takes, 37.9 s in all (62 %).
- **Bridges:** 7 bridges, 23.7 s in all (38 %).
- **Beats:** the takes hold 18 beats, each 1.2–3.9 s long (median 1.9 s). That is 28 beats per minute of take time; take A alone runs at 32 per minute.
- **Missing numbers:** act 2 has no S08–S10 and no S13. Bridges B1–B2 and B3 stand where those shots would be. (I) The shots that needed close acting became generated bridges.

### 3.2 Inside a take
- The camera never stops and never cuts at a beat border. (M)
- At a beat, the story step changes: the person's state label on the map changes (khoai-angry, crying, walk, praying, happy), and so do the header's lens numbers. (M)

### 3.3 Hidden cuts
- There are two in the whole film, both in take A: S02→S03 at 29.50–29.60 s and S06→S07 at 35.60–35.70 s. (M)
- In each, the rail passes close behind a bamboo stalk. The stalk fills the frame for exactly 3 frames (0.1 s), entering from one side and leaving by the other. (M)
- The map marks each place with a white dot labelled "cắt ẩn". The rail continues straight through. (M)
- The other four beat borders of take A are continuous. (M)
- (I) The demo's people are green-screen clips on cards ("thẻ green-screen"), so a hidden cut is where one clip can be swapped for the next unseen. Our rigs pose continuously, so we need hidden cuts only for a jump in time or place.
- Act 2 opens with the frame covered by a bamboo stalk. This is the incoming half of the act wipe (§3.5). (M)

### 3.4 Bridges
- There are 7, each 2.55–4.57 s long. Veo makes 4, 6 or 8 s clips, so they were trimmed. (M)
- They come in two kinds. (M)
  - **Push in and out:** push in to a close acting beat (praying hands that glow, a laughing face, the landlord eating), then pull out to the next take's first frame.
  - **Crossing object:** end on an object crossing the lens: the fan in B0a and B0b, a bamboo leaf in B3.
- On every bridge the board says: "Không có camera 3D: Veo đi từ frame 3D cuối tới frame 3D kế tiếp" ("no 3D camera: Veo goes from the last 3D frame to the next 3D frame"). (M)
- Most of the film's still frames sit at the bridge joins, plus a 1.2 s near-freeze inside B0b at 8.1–9.3 s. The generated clip repeats or holds the frame it was given. (M)

### 3.5 Act change
- Act 1 ends (B0d) on a green bamboo shoot, held in chopsticks, that fills the frame. Act 2 opens on a bamboo stalk filling it. (M)
- This is a matched natural wipe: both covers are green, vertical and full-frame. (M)

### 3.6 Lens, height, focus
The panel-1 header reads, for example, "Ray one-take · fov 52° · cao 0.73 m · nét 5.1 m" (cao = height, nét = focus distance).

| t (s) | Header | fov | Height | Focus |
|---|---|---|---|---|
| 10.0 | B0b · BRIDGE AI (Veo 3.1) | – | – | – |
| 16.0 | O04 · TAKE G · 3D | 50° | 4.82 m | 22.5 m |
| 26.0 | S01 · TAKE A | 50° | 0.56 m | 5.9 m |
| 30.0 | S03 · TAKE A | 54° | 0.89 m | 2.8 m |
| 34.0 | S05 · TAKE A | 56° | 1.16 m | 2.9 m |
| 47.0 | S11 · TAKE C | 49° | 4.42 m | 6.7 m |
| 50.0 | S12 · TAKE C | 48° | 3.26 m | 3.8 m |
| 57.0 | S14 · TAKE E | 55° | 4.15 m | 7.5 m |

- **fov:** 48–56°. It changes a little between beats, with no visible zoom. (M)
- **Height:** take A stays low, at 0.4–1.2 m on the height curve. Crane rises reach ~4.8 m (take G) and ~9 m (take C). (M)
- **Focus:** follows the subject, from 2.8 m to 22.5 m. (M)
- (I) The 3D panel looks like three.js, which states fov as the vertical angle. Our kit's `fov` is horizontal (`kit/cam/cam3d.ts`), and the demo film is 9:16 where ours is 16:9. The angles therefore do not carry over as they are.

### 3.7 Motion, measured with our meter
Method: `motionmeter.frame_deltas` on a crop of the demo's film panel (560 × 996 px, 30 fps), with its beats and bridges as shots. The comparison is our 2-minute film from this branch.

| | Demo film panel | `bright-life-cam-2m` (ours) |
|---|---|---|
| Mean | 9.73 | 3.91 |
| Still frames | 3.2 % | 1.5 % |
| Shot median | 8.93 | 2.99 |
| Weak shots | 0/25 | 28.6 % |

- **Take beats:** the median of the beat medians is 10.8. The lowest is 4.8, on the opening beat O01. (M)
- **Bridges:** median 8.0. The lowest is 2.1, on B0b. (M)
- **Still frames:** all of them are at bridge joins or inside B0b. No 3D take has one. (M)
- **Caution:** the demo's painted bamboo world has far more texture than our flat colours, and the same camera move gives bigger frame differences on texture. So 9.7 is not a direct target. What carries over is the pattern: no beat is weak, because the camera never stops. (I)

### 3.8 The board
The board is 1920 × 1080, in three panels.

**Panel 1, "Đường camera"** (camera path), seen from above (M):
- **Rails:** the whole planned rail of every take is drawn dim from frame 0, one colour per take: take 1 blue, G green, A cyan, C green, E purple. The part already travelled is drawn bright and thicker, and grows as the camera moves.
- **Bridges:** drawn as dashed orange lines, labelled "camera ảo (bridge AI)" (virtual camera).
- **Hidden cuts:** white dots on the rail, labelled "cắt ẩn" (hidden cut).
- **Map view:** pans smoothly to follow the camera.
- **The world:** bamboo as green dots, the rock as a grey circle ("tảng đá"), and props as gold dots with their names ("tre trăm đốt", "cây tre thần").
- **People:** each person is a cyan dot with a facing tick and a label giving the character and state ("khoai-angry", "but-appear").
- **Scale:** a 1 m scale bar.
- **Header:** the beat and take ("S03 · TAKE A") above the lens line. On a bridge it reads "B1 · BRIDGE AI (Veo 3.1)", with the note quoted in §3.4.

**Under panel 1** (M):
- **Beat strip:** the strip of the current act has one cell per beat or bridge; the current cell is bright.
- **Height curve:** "độ cao camera · 0–10 m" (camera height), with one continuous curve per take in its colour, bridges dashed, and a cursor.
- **Scale per act:** the strip and the curve show one act at a time. The cursor moves at 22.0 px/s in act 1 and 14.0 px/s in act 2.

**Panel 2, "Bố cục 3D"** (3D layout) (M):
- **View:** the textured set, seen from behind and above the film camera.
- **Frustum:** an orange wireframe pyramid labelled "camera phim" (film camera).
- **Cards:** each card is a blue rectangle showing its picture ("thẻ green-screen · …").
- **Rail:** a cyan line in 3D.
- **Legend:** camera phim / thẻ green-screen / ray one-take / bridge AI.

**Panel 3, "Phim hoàn chỉnh"** (the finished film): vertical 9:16, at x 1290–1850, y 70–1065. (M)

## 4. What the sources say

### 4.1 Fake oners and hidden cuts
- **What hides a cut** (S: NFS 1917, Videomaker, NFS oner-with-cuts, Laughing Squid, Cinemablend, NFS 2025):
  - things crossing the lens: a cart, a file of soldiers, a passer-by ("body-crossing");
  - the camera passing behind something fixed: fence posts, walls, the concrete post in Total Recall "for a second";
  - a blackout: Rope pushes into a dark jacket, 1917 goes into the bunker;
  - a whip pan with motion blur;
  - a tilt up to the sky and back down;
  - cutting on the move as a subject leaves an extreme close-up.
- **Two main methods**, per Videomaker: the whip pan and occlusion. Occlusion lasts "a matter of frames".
- **Planning the joins** (S: NFS 1917, Deakins):
  - The editor chose each join on set, and the next take was built from it: "We were buying our next day based on the decisions we were making."
  - Everything must match at the join: "You can't stitch two shots together if someone's hand is a few inches off", and "every step, glance, and gesture had to sync across takes."
  - The light must match: scenes were rehearsed at the same time of day, and it "has to be cloudy for that whole time".
  - One base lens served almost the whole film: a 40, with a 35 in the German bunker and a 47 at the river.
  - Deakins kept "a schematic of every set of where the camera was going to be relative to the actors and the action", printed with stills of key moments: "keyframes that, as far as I was concerned, we had to get to".
  - Takes were broken where the performance could split, where the location changed (field to studio set), and where the operator needed a rest. Within one take, the camera went from a crane to grips walking it to a crane on a vehicle, without a cut.
- **Take lengths:** from a few seconds to 8.5–9 minutes in 1917. Rope's reels held 10 minutes. (S)
- **Vary the device.** "While Rope only used a single method to hide the breaks, Birdman uses several", and Rope's cuts read as "a little more obvious". (S Cinemablend)
- **Keep the music running** through the join (S NFS Iconic, on Spectre). Put cuts where attention is low and at changes of place (S Laughing Squid, NFS Iconic).
- **How it fails** (S NFS 2025, NFS Rope):
  - choreography "even slightly off";
  - light changing during a take;
  - hard cuts left uncovered (Rope);
  - a style that "drew too much attention to itself".
- **Not stated anywhere:** hidden cuts per minute, cover length in frames, or a rule for matching brightness.

### 4.2 Natural wipes
- **When to cut:** "while the person or object is fully blocking the frame at both locations" (S Ross, Videomaker). The incoming shot "starts with the lens blocked" (S Bruno).
- **The wiper must belong in the scene:** "this method only works if the object blocking the lens appears natural for the space of the scene" (S Bruno). Cross it during a move with a reason, such as tracking past a wall (S Wikipedia).
- **Shorter is better:** "the shorter length of time the wall blocks the lens in the transition, the more effective the technique" (S Bruno).
- **What to match:** "color, brightness, shape, size, or context" (S Bruno), plus motion direction, exposure and spatial logic (S HowToFilmSchool).
- **Distance:** "The closer the object is to the lens, the faster and more complete the wipe effect will be." (S HowToFilmSchool)
- **Smoothing:** a very short dissolve between the two wipers can help, and a sound hit can land on the moment of full cover (S Bruno).
- **How it fails:** partial cover ("the cut may feel abrupt"), a cut too early or too late, mismatched direction, an exposure jump, a gimmicky or overused wipe. (S HowToFilmSchool)
- **Thin objects:** a single lamp post works only as the seam of a split screen between two passes with exactly the same camera move (S PremiumBeat, Back to the Future II).
- **Geometry** (I, from the pinhole model; our `fov` is horizontal and the frame is 16:9):
  - A flat, centred wiper of width w and height h at distance z covers the frame when w ≥ 2z·tan(fov/2) and h ≥ 2z·tan(fov/2)·9/16. At fov 50°, that is w ≥ 0.93z and h ≥ 0.52z.
  - With the rail moving sideways at v m/s, full cover lasts (w − 0.93z)/v seconds, and the wiper's edge takes 0.93z/v seconds to cross the frame.
  - Example: a 0.30 m post at 0.25 m, passed at 0.5 m/s, covers for 4 frames, and its edge takes 14 frames to cross, which is a slow wipe.
  - Example: a 0.08 m bamboo stalk 0.05 m from the lens, at the same speed, covers for 2 frames, and its edge crosses in about 3 frames. That is close to the demo's quick wipe.
  - A stalk that thin covers the frame only nearer than 0.086 m, closer than our general near limit of 0.25 m.

### 4.3 Rails (Cinemachine 3.1 and 2.8 manuals)
- **Even speed:** position along the rail in "Distance" units gives even speed (I: reason). Data stored in "Knot" units stays valid when knots move ("Knot is the recommended value because it remains robust if the spline points change"). (S)
- **Smooth paths:** the recommended path "passes through all waypoints" with "first and second order continuity", and its tangents are set automatically. Hand-set tangents "might cause jerky motion". (S)
- **No nearest-point on arcs:** on an arc, moving the target a small distance "can cause the camera to move large distances on the spline". (S)
- **Aim:** LookAt targets are keyed along the rail: "as the camera arrives at the position on the spline, it looks at the specified place". Easing runs from 0 (linear) to 1, which "will slow down and briefly pause the rotation". (S)
- **Axes:** world up is used, roll is kept separate, and offsets are in rail axes: "X is perpendicular to the spline, Y is up, and Z is parallel". (S)
- **No damping:** damping across or up pulls the camera off the rail (S), and damping that carries state from frame to frame breaks seeking (I). Our kit already computes every frame purely from its number.
- **Blends and cuts** (S):
  - "A Cinemachine blend is not a fade, wipe, or dissolve": it moves position, aim and lens together. A cut is a "Zero-length blend".
  - "Inherit Position" starts the incoming camera where the current one is.
  - A Camera Cut Event fires when a camera goes live with no blend.
  - Timeline picks shots by explicit frame ranges, "precise, to-the-frame".
- **Our path type** (I): R3 chose a monotone cubic, which never overshoots, over a C2 spline. Keep that choice, because an overshoot shows as `cam_reverse`, and add arc length on top.

### 4.4 Bridging shots
- **Purpose:** a bridge repairs "a jump in time, place, or narrative flow" and keeps "clarity and geography for the audience". (S NFS, HowToFilmSchool, StudioBinder)
- **Linking:** both sides share "the same camera angle or movement", or a connected intention, with one anchor that holds through the join: the eyes, a clock, a map. (S NFS, StudioBinder)
- **Plan it:** a bridge is unobtrusive and has one job. Plan it in the storyboard, or post has "no good options". (S StudioBinder)
- **Length:** no source gives a bridge length; dissolves run "24-48 frames (or ~1-2 seconds)". (S StudioBinder)
- **Without a generator** (I):
  - Every bridge type in the film sources is an ordinary shot or edit: a time cue, a motif close-up, a match cut, an invisible wipe, a whip pan, a dissolve, or a J/L-cut.
  - A camera move from take A's last pose to take B's first pose is an exact, repeatable version of Google's first-and-last-frame workflow.

### 4.5 Generated bridges: the state on 2026-12-12
- **What Veo promised:** Veo 3.1's first and last frames "Create smooth, natural scenes that bridge two different images". (S Google Developers blog, Oct 2025)
- **What one tester found** (S DataCamp):
  - Both ends match, but "they don't transition naturally between the two".
  - Voices drift between clips.
  - Generations failed "without a clear reason".
- **Gemini API:** the Veo models (`veo-3.1-generate-preview`, its fast and lite versions) were shut down on 2026-10-22: "The Veo 3.1 Preview in the Gemini API has been shut down." (S aistudio.google.com/docs/video and deprecations)
- **Google's enterprise platform** (S docs.cloud.google.com Veo 3.1 model and request-schema pages):
  - Veo 3.1 continues there as GA models, `veo-3.1-generate-001` and `veo-3.1-fast-generate-001`, in us-central1 only.
  - Pay-as-you-go is "Not supported"; it can only be bought as provisioned throughput or fixed quota.
  - A request takes `image` plus `lastFrame` and gives 4, 6 or 8 s (8 by default) at 16:9 or 9:16, 24 fps.
  - Prompts are English only, audio is on by default, and Fast accepts a last frame.
  - The price table was not read.
- **Gemini Omni:** the Gemini API now offers `gemini-omni-1.2-flash` (3–15 s with audio) at about $0.07/s at 720p and $0.104/s at 1080p (upsampled). The enterprise page lists first and last frames for Omni at 3–10 s. Whether the Gemini API version accepts a last frame was not read. (S)
- **For us** (I): generated bridges cost money, need the user's approval each time, carry provenance marks, invent their middle, and do not keep our rigs exact. Rendered bridges have exact ends, no drift and no cost.

### 4.6 Previs, techvis and the overhead
- **The overhead** is "a birds eye view drawing that shows the scene and the camera setups". "The setups are numbered in the sequence they will be shot", for planning "camera and light positions and movement". Alone it is "overly simplistic" for dynamic camera work. (S UT)
- **The Third Floor** (Avatar: The Last Airbender case study) (S):
  - "Previs shots were translated into bird's-eye view techvis using Unreal", "informing precise camera and cast positioning".
  - The view showed what the camera sees, where it cannot shoot, and distance limits for actors and props.
  - Each zone carried an alphanumeric address, and "Color coding emerged as a fundamental aspect".
- **Halon** (S):
  - Techvis turns camera and rig moves into "practical, executable production data".
  - Previs "mapped the principal action, camera positions, timing and spatial relationships".
  - A toon-shaded previs style was built to cut alongside storyboard panels without a jar.
- **Lens:** "THE ONLY THING THAT AFFECTS PERSPECTIVE IS THE CAMERA TO SUBJECT DISTANCE", and a zoom is not a movement. (S UT)
- **The line:** the 180° line and eyelines matter, a scene can have "multiple, or changing lines", and camera or subject moves can flip screen direction. (S UT)
- **Not found:** no page formally defines techvis or postvis, and no page gives drawing conventions for field-of-view wedges, scale bars or cut marks.

### 4.7 2.5D cards
- **Origin:** parallax "grew out of the multiplane camera technique", and "This depth cue is created by relative motion of layers." (S Wikipedia 2.5D)
- **Limit:** a billboard is seamless only "when the geometry is sufficiently distant". (S Wikipedia 2.5D)
- **Facing:** keep "the layers always face the viewpoint in order to avoid any angle deformation". Scoffié had to work a 360° move backwards around animation that was already finished. (S 80.lv)
- **Draw order:** moving a card in z "does not convey the sense that it is behind or in front of another element", so draw order must be set explicitly. (S Nuke Card3D)
- **Orbit limit:** no source gives a number. R7 keeps ours at ≤ 30° around a visible person.

## 5. Rules for our kit

Each rule is tagged with where it comes from. The thresholds are starting values for the spec.

**Takes and rails**
- **CC-01.** A take is one rail: one path and one time-to-distance curve, from its first frame to its last. Every timeline shot belongs to exactly one take or one bridge. (M; S Cinemachine)
- **CC-02.** Break takes where the set changes, where the performance splits, or where time or place jumps. (S Deakins) The demo's takes run 5–13 s (M); longer is fine (S).
- **CC-03.** Choose the joins (hidden cuts, bridges, act wipes) first, then build each take out from them. (S 1917 editor)
- **CC-04.** Move along the rail by arc length. Ease in only at the take's start and out only at its end; velocity stays continuous across beat borders. (S Cinemachine; M)
- **CC-05.** The keys are the beats' key poses: each beat has one pose the camera must reach at a set moment (S Deakins keyframes). The path passes every key without overshoot (R3). Keys belong to their beat, so retiming a beat moves its key with it (S knot units; I).
- **CC-06.** Aim at look-at targets keyed per beat (a head, a prop), eased between beats. Never aim by a nearest-point search. (S Cinemachine)
- **CC-07.** Calm: no shake and no damping state. Position, aim and lens are pure functions of the frame. (Memory: calm camera; S Cinemachine)
- **CC-08.** One base fov per film. Inside a take it may change by ≤ ~8°, and only smoothly; it never changes across a join. (M 48–56°; S Deakins one lens; I)
- **CC-09.** Keep takes low (0.4–1.2 m) for character drama, and use crane rises for reveals. (M)
- **CC-10.** Focus follows the subject. (M; FR-006)

**Beats**
- **CC-11.** A beat is not a cut. At a beat the story step changes (acting, framing); the camera's flow does not. (M)
- **CC-12.** Acting runs continuously through a take: a person's place, pose and props are the same on both sides of a beat border (S 1917). So each take is written as one performance, with beats as time windows inside it. (I)

**Hidden cuts**
- **CC-13.** Use a hidden cut only for a jump the take cannot show: time, place or costume. The demo has 2 in the whole film, both in take A (13.2 s). (M)
- **CC-14.** Cut only while a wiper covers the whole frame on both sides: ≥ 98 % of the pixels on the last frame before the cut and on the first frame after it. (S Ross, Bruno; I for 98 %)
- **CC-15.** Full cover lasts 2–6 frames (the demo: 3) and never more than 10. (M; I)
- **CC-16.** The wiper is a set object that belongs to the place: a post, a trunk, a wall edge, a door frame, or a person crossing. Never add one only for the cut. Place it where the cut is planned while building the set. (S Bruno, HowToFilmSchool, NFS: sets "built around the shot")
- **CC-17.** The rail carries straight through the cut, with the same pose and velocity on both sides. (S Wikipedia, Cinemachine Inherit Position; M)
- **CC-18.** The wiper enters from one side and leaves by the other, and its screen speed keeps the same sign across the cut. (S HowToFilmSchool, Ross; M)
- **CC-19.** For a quick wipe like the demo's, the wiper is a few centimetres from the lens. That needs a nearer clip limit for wiper objects than the general 0.25 m. `clipNear(poly, near)` already takes the limit as an argument. (I; §4.2)
- **CC-20.** Vary the device (body-crossing, post, wall edge, push into dark), and keep two hidden cuts at least ~4 s apart. (S Cinemablend; I for 4 s)
- **CC-21.** Music and ambience run through the cut. A sound hit may land on the frame of full cover. (S NFS Iconic, Bruno)

**Bridges**
- **CC-22.** A bridge is one continuous move from the last frame of one take to the first frame of the next, matching both exactly: pose, velocity and lens. (M; S Inherit Position; I)
- **CC-23.** Within one set, render the move itself. Across two sets (M bridge kinds; S Rope push-in, natural wipe):
  1. push in to a close acting beat (a face, hands, a prop) until a near subject or a wiper covers the frame;
  2. swap the set while the frame is covered;
  3. pull out into the next take.
- **CC-24.** A bridge does one job and keeps one anchor in view, such as the face or the prop. (S NFS, StudioBinder)
- **CC-25.** A bridge lasts 2.5–4.6 s (M), with no repeated or frozen frame at either end (M: the demo's still frames sit at its Veo joins).
- **CC-26.** No generated video without the user's approval (standing rule). The plan assumes rendered bridges. (I)

**Act changes**
- **CC-27.** Between acts, use a matched natural wipe. The outgoing part ends on a near object filling the frame, and the next take opens covered by a similar one in colour, brightness, shape and direction. (M; S Bruno)

**Cards**
- **CC-28.** R7 stands (S 2.5D, 80.lv, Card3D):
  - cards turn with the camera;
  - the camera orbits ≤ 30° around a visible person;
  - parallax comes from depth gaps and camera travel, never from zoom;
  - draw order is set explicitly.

**Board**
- **CC-29.** Map panel (M; S UT overhead, The Third Floor):
  - **Rails:** every take's planned rail, dim from frame 0, in its take colour. The travelled part is bright and thicker.
  - **Joins:** bridges as dashed lines in one bridge colour, hidden cuts as dots with labels.
  - **World and people:** set objects drawn with names, people as a dot with a facing tick and a "name-state" label.
  - **Field of view:** a wedge from the camera.
  - **View and scale:** the view pans smoothly with the camera; a 1 m bar.
- **CC-30.** Under the map: a beat strip per act, with bridges as their own cells and the current cell bright; and a camera-height curve per take (bridges dashed) with a cursor. (M)
- **CC-31.** 3D panel: the set in the film's own look, the frustum as a wireframe pyramid, each card showing its picture, the rail as a line, and a legend. (M; S Halon: previs drawn in the film's style)
- **CC-32.** The header names the beat and take, then the lens: fov, camera height, focus, and distance to the subject. (M; S UT lens page)
- **CC-33.** The same IDs (beats, takes, bridges, cuts) appear on the map, the strip and the film. (S UT numbered setups, The Third Floor addresses; I)
- **CC-34.** The film panel is the film itself (FR-012, SC-006).

**Checks** (proposed rules for `remotion camcheck`, beside the seven current rules; thresholds I)

| Rule | Fails when | Source |
|---|---|---|
| `cut_cover` | A cut inside a take has < 98 % of the frame covered on either side | S Ross, Bruno; I |
| `cover_long` | Full cover lasts more than 10 frames | I |
| `wipe_dir` | The wiper's screen speed changes sign, or by more than 30 %, across the cut | S HowToFilmSchool; I |
| `beat_seam` | Camera pose or velocity jumps at a beat border inside a take (extends `cam_jump` across beats) | S Cinemachine; I |
| `bridge_ends` | A bridge's first or last frame differs from its takes' (pose, velocity, fov) | I |
| `hard_cut` | A cut is neither covered nor a take–bridge join | M |
| `join_hold` | Frames repeat or freeze at a join | M |
| `actor_jump` | A person's place or pose jumps at a beat border with no hidden cut | S 1917; I |

`<Id>CamData` should also carry `isCut` per frame (S Cinemachine), so the board and the checks know where cuts are.

## 6. Our kit today against the standard

| Area | Branch today | Standard | What changes |
|---|---|---|---|
| Unit of camera move | One move per shot. `autoCam` plans each shot alone (sideways drift plus push, eased at its own end). `camPath`/`shotOn` exist, but a shot may take its own path. | One rail per take; beats are slices of it | A take layer above shots. The automatic camera plans one rail per take. |
| Speed | Per-axis monotone cubic in time | Arc length plus one speed profile per take | A length table and a time-to-distance curve |
| Beat borders | A hard cut and a fresh ease at every shot | No cut, continuous velocity | Cuts only where §5 allows them |
| Cuts | At every shot border | Only hidden cuts and take–bridge joins | `isCut` per frame |
| Wipers | One near limit for everything (`NEAR = 0.25 m`) | Wipers a few cm from the lens | A per-object near limit for wipers (changes FR-002) |
| Bridges | None | Rendered continuous moves | Bridge parts in the timeline |
| Acting | Each shot is a pure function of its own time; people may jump between shots | One continuous performance per take | Shots read take time; `actor_jump` check |
| Board map | Only the current shot's leftover path (dashed), the set outline, no world, no other takes | §5 CC-29 | Redraw panel 1 |
| Board strip | Shot strip and height over the whole film | Beat strip per act with bridges; height curve per take | Redraw panel 4 |
| 3D panel | Floor grid, dashed path of the current shot, frustum lines | Set in its look, frustum pyramid, cards with pictures, rail, legend | Restyle panel 2 |
| Checks | 7 rules | Plus the 8 above | New rules in `tiers.RM_CAM_RULES` |
| Motion target | SC-001: +30 % on the proof clip | The demo has no weak beat (0/25) because takes never stop | Restate SC-001 and SC-002 |

## 7. Order of work for one film (camera first)

1. **Beats:** the timeline's shots, from the script, as now.
2. **Takes and joins:** group the beats into takes, then mark the hidden cuts, bridges and act wipes. Choose joins first. (S 1917)
3. **Set:** build the set in metres, with the wipers at the planned cuts. (S)
4. **Rails:** one per take, with a key pose per beat, look-at targets and a speed profile. Bridges are moves, or covered swaps.
5. **Review the camera:** run `remotion camboard` and `remotion camcheck` before any acting. (FR-016)
6. **Acting:** one continuous performance per take, with beats as windows inside it. (S Deakins: the actors' beats are the camera's beats)
7. **Render and check:** render, run the motion gate, and check continuity across every join.

## 8. Open questions for the spec update

1. **Bridges:** render them ourselves (recommended), or pay for generated ones? Veo 3.1 now lives only on Google's enterprise platform, and Gemini Omni 1.2 Flash costs about $0.07–0.10/s.
2. **Cut grammar:** should films with the 3D camera drop the cut grammar learned from bright-suburb? Its `camera.json` has 82–92 % push-ins and a hard cut at every shot. If so:
   - `qc plan` must count beats, not cuts, for rhythm;
   - the `qc shots` rule against the same size and angle twice in a row must not apply inside a take.
3. **Wiper near limit:** may wiper objects clip at ~2 cm while everything else keeps 0.25 m?
4. **Motion targets:** replace SC-001's "+30 %" with "0 weak beats in takes and a mean > 4", or keep it?
5. **`camera.json`:** the open idea of tying the automatic camera to `camera.json` gives way to the demo-derived take and beat numbers above. Those reference measurements describe cut-based shots.
6. **Existing films:** do films whose acting jumps between shots (yawn-sleep and others) get converted, or does the standard apply to new films only?

## 9. Sources

**Confidence key:**
- high: official documentation or a primary practitioner;
- medium: a practitioner article or edited reference;
- low: a listicle, marketing or a summary of a video.

**Fake oners, hidden cuts**
- Deakins Q&A on 1917, No Film School, 2019 (high): https://nofilmschool.com/roger-deakins-1917-one-shot
- "Where Were the Hidden Cuts in 1917?", No Film School, 2020 (medium): https://nofilmschool.com/1917-camera-edits-oner
- "How and why to master the invisible edit", Videomaker (medium–high): https://www.videomaker.com/mastering-the-invisible-edit/
- 1917 one-take trick, No Film School, 2025 (low–medium): https://nofilmschool.com/1917-one-take-movie-trick
- Oners with cuts, No Film School, 2021 (low–medium): https://nofilmschool.com/oner-with-cuts
- Texas switch, No Film School, 2024 (medium–low): https://nofilmschool.com/texas-switch-definitions-examples
- Five iconic invisible cuts, No Film School, 2026 (low): https://nofilmschool.com/iconic-invisible-cuts-in-movies
- Hidden editing in Rope, No Film School, 2013 (low): https://nofilmschool.com/2013/10/understanding-hidden-editing-in-hitchcocks-rope
- Long takes, No Film School, 2025 (low): https://nofilmschool.com/best-long-takes and https://nofilmschool.com/movie-filmed-in-one-take
- Long take, Wedio, 2021 (low, marketing): https://www.wedio.com/en/learn/long-take
- Birdman (low): https://laughingsquid.com/how-the-hidden-edits-used-in-birdman-made-it-appear-as-if-it-were-filmed-in-one-continuous-shot/ and https://cinemablend.com/new/Birdman-See-All-Places-Where-Camera-Actually-Cut-90537.html

**Natural wipes**
- Tony Bruno, "Wipers au Naturel", Videomaker (medium–high): https://www.videomaker.com/article/f5/12726-wipers-au-naturel/
- Peter John Ross, "Transitioning Naturally", Videomaker (medium–high): https://www.videomaker.com/article/c1/13743-tutorial-transitioning-naturally/
- Foreground wipe, HowToFilmSchool (medium): https://howtofilmschool.com/dictionary/foreground-wipe/
- Wipe (transition), Wikipedia, needs citations (medium): https://en.wikipedia.org/wiki/Wipe_(transition)
- Edits hidden in front of your eyes, PremiumBeat, 2022 (low–medium): https://www.premiumbeat.com/blog/film-edits-hidden-in-front-of-your-eyes
- Natural wipe, Adobe (low, marketing): https://www.adobe.com/creativecloud/video/hub/ideas/what-is-natural-wipe-in-video-editing.html

**Rails (high, official manuals)**
- Cinemachine 3.1 manual: https://docs.unity3d.com/Packages/com.unity.cinemachine@3.1/manual/. Pages read: CinemachineSplineDolly, CinemachineUsingSplinePaths, CinemachineSplineCart, CinemachineSplineDollyLookAtTargets, CinemachineSplineRoll, CinemachineSplineSmoother, CinemachineBrain, CinemachineBlending, concept-camera-control-transitions, ControllingAndCustomizingBlends, CinemachineCamera.
- Cinemachine 2.8 manual: https://docs.unity3d.com/Packages/com.unity.cinemachine@2.8/manual/. Pages read: CinemachineDolly, CinemachineBodyTrackedDolly, CinemachineSmoothPath.

**Bridging shots**
- StudioBinder, bridging shots (medium): https://www.studiobinder.com/blog/bridging-shot-in-movies/
- StudioBinder, editing transitions (medium): https://www.studiobinder.com/blog/types-of-editing-transitions-in-film/
- HowToFilmSchool, bridge shot (medium): https://howtofilmschool.com/dictionary/bridge-shot-film/
- No Film School, bridging shot, 2024 (low): https://nofilmschool.com/bridging-shot

**Generated bridges**
- Google Developers blog, Oct 2025 (official): https://developers.googleblog.com/en/introducing-veo-3-1-and-new-creative-capabilities-in-the-gemini-api/
- Google Cloud prompting guide for Veo 3.1, Oct 2025 (official): https://cloud.google.com/blog/products/ai-machine-learning/ultimate-prompting-guide-for-veo-3-1
- Flow update (marketing): https://blog.google/technology/ai/veo-updates-flow/
- DataCamp tester, 2025 (medium, one tester): https://www.datacamp.com/tutorial/veo-3-1-complete-guide-with-examples
- Gemini API, current (official): https://aistudio.google.com/docs/video, https://aistudio.google.com/docs/pricing and https://aistudio.google.com/docs/deprecations
- Enterprise platform (official):
  - https://docs.cloud.google.com/gemini-enterprise-agent-platform/models/veo/3-1-generate
  - https://docs.cloud.google.com/gemini/platform/models/video/generate-videos-from-first-and-last-frames
  - https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/rest/Shared.Types/VideoGenerationModelInstance
  - https://docs.cloud.google.com/gemini-enterprise-agent-platform/reference/rest/Shared.Types/VideoGenerationModelParams

**Previs, techvis, overhead**
- UT Austin RTF318 wiki (medium):
  - Overheads: https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022346
  - The 180 degree rule: https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022530/The+180+degree+rule
  - Screen direction: https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022682/Screen+direction
  - The shot described by movement: https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80022526/The+shot+described+by+movement
  - The lens and perspective: https://cloud.wikis.utexas.edu/wiki/spaces/rtf318/pages/80019890/The+lens+and+perspective
- VES Handbook excerpts on VFX Voice (high):
  - https://www.vfxvoice.com/what-is-storyvis
  - https://www.vfxvoice.com/ves-handbook-virtual-production/
- The Third Floor case study, Avatar: The Last Airbender (medium): https://thethirdfloorinc.com/5841/avatar-the-last-airbender/
- Halon case studies (medium–low): https://www.halon.com/work/john-wick and https://www.halon.com/work/ford-v-ferrari
- "The reality of virtual filmmaking", VFX Voice, 2018 (medium): https://www.vfxvoice.com/the-reality-of-virtual-filmmaking/
- Previsualization, Wikipedia (medium): https://en.wikipedia.org/wiki/Previsualization

**2.5D**
- 2.5D, Wikipedia (medium): https://en.wikipedia.org/wiki/2.5D
- Nuke Card3D, Foundry (high):
  - https://learn.foundry.com/nuke/content/reference_guide/transform_nodes/card3d.html
  - https://learn.foundry.com/nuke/content/comp_environment/transforming_elements/core_transforms_3d.html
- 80.lv, 2026 (medium): https://80.lv/articles/inside-the-making-of-2-5d-parallax-animation-for-music-artist

**Could not be read**
- https://www.diyphotography.net/?p=75221 returned 404.
- The SIGGRAPH Asia 2012 previs course PDF returned 403.
- The VES Virtual Production Field Guide vol. 2 PDF is over 10 MB.

**Not read**
- The Veo 3.1 price table: https://cloud.google.com/model-garden/pricing#veo
- The Veo prompt guide
- https://www.vpglossary.com/
- The Vashi Visuals breakdown of Rope
- The Unity Splines tangent modes

**What no source gave**
- Cover length in frames: our only number is the demo's 3.
- Hidden cuts per minute.
- A techvis data sheet.
- Drawing conventions for board wedges, scale bars or cut marks.
- How to match camera speed at a join.
- An orbit limit for cards.
