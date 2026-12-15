# Contract: kit/cam API (TypeScript)

Import: `import { … } from '../../engine/cam';`. It is not re-exported from `'../../engine'`, so films that do not import it are unaffected (code and hash, research R1). All functions are pure.

## Camera and projection (`cam3d.ts`)
```ts
type V3 = [number, number, number];
type Cam3 = { pos: V3; yaw: number; pitch: number; fov: number; focus: number; dof?: number };
fPx(cam): number                                         // 960 / tan(fov/2)
project(cam, p: V3): { x: number; y: number; k: number; d: number } | null   // null when d < NEAR (0.25 m)
blurOf(cam, d): number                                   // 0 unless cam.dof; ≤ 28 px
bearing(cam, p: V3): number                              // deg, for card turns and orbit checks
```

## Paths (`path.ts`)
```ts
type CamKey = { t: number; pos: V3; look?: V3; yaw?: number; pitch?: number; fov?: number; focus?: number; ease?: 'in' | 'out' | 'both' };
camPath(keys: CamKey[]): CamPath                         // monotone per channel, no reversal between keys
pathAt(path, t): Cam3
shotOn(path, t0): (t) => Cam3                            // a shot's window on a scene path
```

## Old rooms (`roomcam.ts`)
```ts
roomWorld(room: Room, o?: { width?: number }): RoomWorld          // one line per room (default width 6 m)
applyRoomCam(rw, c: { x: number; y: number }, cz: number, turn?: { yaw?: number; pitch?: number }):
  { T: string /* SVG transform for the whole set */, moved(p, w): Pt, cam: Cam3 /* in meters, for probes */ }
resetRoom(room): void                                    // restores P, Q, s, vp (call at shot start)
autoCam(rw, o: { framing: { x: number; y: number; zoom: number }, subjectW: number, near?: { w: number; x: number },
                 t: number, len: number, f: number }): { c, cz, pan: Pt }
roomCamFromPath(rw, cam: Cam3): { c, cz, turn }          // a meters camera mapped onto a converted room
```
Guarantees:
- With `c = {0,0}`, `cz = 0` and no turn, `P', s', Q', vp'` equal the originals exactly.
- `autoCam`: the nearest card slides ≤ 200 px against the subject, the nearest thing grows ≤ 10 %, and the near card ends away from the subject.

## World sets (`world.tsx`)
```tsx
<Shoot cam={Cam3}>…</Shoot>                              // camera context for the world components
<Ground y={0} color extent? /> <Wall a={V3} b={V3} h fill>{children}</Wall> <Plane pts={[V3, V3, V3, V3]} fill /> <Box3 min max top front side />
<Billboard at={V3} w h>{node}</Billboard>                 // affine at its centre, hidden behind the near limit
<SkyBand stops={[…]} />
<DepthStack items={[{ d, key, node, sharp? }]} id />      // screen-space things far to near, depth blur shared per band
horizonY(cam): number                                    // where the horizon crosses the frame
useCam(): Cam3
```

## Cards (`card.ts`)
```ts
cardPose(cam, at: V3, facing: number, o?: { h?: number; home?: Cam3; yaw0?: number; flipAt?: number }):
  { x, feetY, scale, depth, yaw, back } | null
flipFrame(pathFn, at, facing, len): number | null        // the one front/back switch frame of a shot
```

## Volume (`volume.tsx`)
The shading is a bevel: the blurred alpha one reach toward the light minus one reach away from it gives the lit edge (and the reverse the shaded edge), tinted and laid over the rig inside its alpha, plus the flat look's drop shadow cast away from the light. Every length is in rig units (the rig applies `rim` in its own scale-1 frame), so the look holds at any size, zoom and render scale. The light angle is exact per frame (each frame renders alone, so there is no need to quantize).
```tsx
const id = useVolumeId();                                 // per shot instance (React useId, safe for url(#…))
<VolumeDefs id={id} light={{ az, el }} camYaw={cam.yaw} look?={{ lit, litO, shade, shadeO, blur, reach, gain }} />
<P look={…} pose={p} shadow={0} rim={id} />               // the rig applies the filter to its body in rig units
<CastShadow id={id} x feetY scale light camYaw fore? />    // contact shadow + soft floor shadow away from the light
lightOnScreen(light, camYaw): { x, up, back, sx, sy }    // the light as the camera sees it
```

## Mode and compositions (`mode.tsx`, `probe.ts`, `board.tsx`)
```tsx
withCam(def: EpisodeDef, o?: { auto?: boolean; volume?: boolean; light?: { az: number; el: number }; board?: boolean }): EpisodeDef & { Cam, CamData, camTotal }
useCamMode(): { on: boolean; auto: boolean; volume: boolean; light }   // off when the film has no withCam
type Probe = { cam: Cam3; set: …; cards: …; subject?: number; path?: …; room?: … };
withProbe(Shot, probe: (t, len, f) => Probe): Shot       // attaches .probe
```
- `Cam`: the four-panel board for every frame of the film (map, 3D layout, film, time strip).
- `CamData`: one frame. It logs `camera.json` in chunks of `{"camdata": i, "n": N, "part": "…"}`.

Root registers `<Id>Cam` and `<Id>CamData` only when `e.Cam` exists.

## Template `mk` (bright-life, not kit)
- `sp.path?: { path: CamPath, t0: number }`: the camera-first path for this shot.
- `sp.cam3?: false`: opts a shot out of the 3D camera (inserts are never touched).
- Each `Who` may have `facing?` (deg). When it is absent, the facing is derived from `yaw` at the home camera.
