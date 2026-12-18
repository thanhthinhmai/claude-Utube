# Contract: kit acting API (`'../../engine/acting'`, re-exported from `'../../engine'`)

```ts
// Turn acting on for an episode. Without this wrapper nothing changes (old code path).
withActing(ep: EpisodeProps, data: { words: Word[]; keys?: Keys; speak?: Speak; narration?: 'off' | 'hero'; hero?: string }): EpisodeProps
// index.tsx:  export const coinFlip = defineEpisode('CoinFlip', withActing(ep, { words, keys: E.keys, speak: E.speak }));

nameLook<L extends Look>(look: L, name: string): L     // register a cast look under a name (coin_cast.tsx)

// Body life for film helpers that also place props: same pose for drawing and props.
liven(pose: Pose, t: number, opts?: { size?: number }): Pose   // no context → returns pose unchanged (same object)

// Pure functions (tested in Node; also used by the probe)
mouthAt(f: number, words: ShotWord[]): 0 | 0.5 | 1
blinkAt(F: number, seed: number, fps: number): number            // F = absolute frame
dartAt(F: number, seed: number, fps: number): number
browAt(f: number, words: ShotWord[], strength: number): number
accentAt(f: number, keyFrames: number[]): { squash: number; tilt: number }
breathAt(F: number, seed: number, fps: number): { squash: number; bob: number }
emphasis(words: ShotWord[], fps: number): boolean[]
```

Rules:
- Every function is pure in (frame, data, seed). No `Math.random`, no Date, no state.
- `Hero` with no context: byte-identical SVG to before (test: render a pose to static markup with and without the module imported).
- `faceAt` keys may end an expression with `!` to snap (old blink swap); otherwise a context blend takes 3 frames.
- Pose fields set explicitly by the film always win: `liven` only adds to `x`, `tilt`, `squash`, legs (shift compensation); it skips the weight shift when `still`, `walking` or a seated leg (`legL.b < -45`) is set; `Hero` only adds head bob, nod, breath squash ≤ 0.006.
- Characters smaller than 0.45 scale skip the face layer (except blinks).
