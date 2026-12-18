# Research: Acting v2 (072)

## R1. Where the acting layer lives
- **Decision**: a React context set by `withActing(episode, data)`. `Hero` reads it together with `useCurrentFrame()`.
  - **No context** (every existing film): `Hero` takes the old code path, line for line.
  - **With context**: the face layer (mouth, blinks, darts, brows, blends) and a small body layer (breath, head bob, nod) run inside `Hero`.
  - **Weight shift and the action accent** go in `liven(pose, t, opts)`. Film helpers that also attach props call it, so the same pose feeds both the drawing and the props.
- **Rationale**:
  - coin-flip draws every person through the kit `Hero`: 111 `Who`, 37 `poseOf` and 53 direct `<P>` calls.
  - A context reaches all of them without touching shots.
  - Props are placed outside `Hero` (`hand(pose)`, `handR(pose)`), so anything that moves the arms or shoulders has to happen before those helpers see the pose.
- **Limits inside `Hero`**:
  - breath squash ≤ 0.6 % about the feet;
  - head bob ≤ 2 px;
  - `headTilt` nods ≤ 4°.
  - The head carries no props, and a 0.6 % squash moves a hand at most about 2 px at scale 1.6.
- **`poseOf` exception**: `poseOf` is a plain function, so it cannot use hooks. It reads a render-scoped value that the provider sets each time it renders. Remotion renders one frame at a time per tab, synchronously, and the value is keyed by the shot, so it stays deterministic. `joints()` and the rig itself never read it.
- **Alternatives**:
  - Rewrite shots: rejected by the spec.
  - Global mutable frame variable read by `joints()`: hidden state, and fragile under concurrent tabs.
  - Everything in `liven`: misses the 53 direct `<P>` calls.

## R2. Who moves the mouth
- **Decision**:
  - A mouth moves only for a character that is marked as the speaker of the words being heard. A mark can come from:
    - `episode.json → speak: {"S12": [{"who": "mom", "from": 3, "to": 9}]}` (word indexes in the shot);
    - a speech bubble the film marks the same way.
  - The default when narration plays with no mark comes from the reference measurement. `acting-learn` counts, per reference shot with narration, whether any on-screen mouth moves.
    - If it moves in at least 30 % of such shots, the default speaker is the shot's main character (the named hero `you` when visible), but only in narration that quotes or describes that character speaking.
    - Otherwise mouths stay shut during narration.
  - Implementation measures this first (task order) and records the result in `profile/acting.json` (`narration_mouth_share`).
- **Rationale**: principle VIII (measure, do not guess). Most What If words are voice-over in second person, and moving the hero's mouth to the narrator's words could read wrong.
- **Alternatives**: always animate the hero's mouth to the narration, or never. Both were rejected until measured.

## R3. Mouth shapes from words
- **Decision**:
  - Per word, the open time runs from start to end (from `words.json` seconds, made shot-relative through `timeline.json`).
  - The syllable count is the number of vowel groups in the word (at least 1). Openness inside the word is `|sin(π·n·u)|`, quantised to 3 levels (closed, half, open) and held at least 2 frames, which gives the genre's "on twos" look.
  - Pauses of 0.3 s or more close the mouth within 4 frames.
  - The open mouth is drawn per expression family: neutral, worried and tired use a dark ellipse; happy uses an open grin scaled down; shock keeps its own shape, bigger when talking.
- **Rationale**: there is no phoneme data and no new audio analysis is needed. Word timings already exist and are accurate to about a frame. The 3-level, on-twos style matches flat 2D cartoon mouths.
- **Alternatives**:
  - Amplitude from `voice.wav` per frame: needs audio decoding in the browser or a new data file. Held as a later option.
  - Phoneme visemes: overkill for this style.

## R4. Face life
- **Blinks**: from a seed (character name, else tree position via `useId`) and the absolute frame. Intervals of 2–6 s, 3 frames shut (½, 1, ½). Combined by max with keyed blinks.
- **Eye darts**: every 1.2–3.5 s (seeded) the `look` target jumps by ±0.15–0.35 in 2 frames, then holds. It is added to the keyed `look` and clamped to −1..1.
- **Brows**: a lift of 0..1 on emphasis words, for the speaker, and for the focus listener at half strength. It rises in 3 frames and decays in 8. For `neutral`, `happy` and `cool`, which draw no brows today, a thin brow is drawn only while the lift is above 0.15.
- **Emphasis words**: a word that ends a clause (punctuation), a number, or a word of 7 or more letters. Spaced at least 1.2 s apart.
- **Expression blends**:
  - `faceAt` keeps its API, and the context version returns `{expr, prev, mix}`.
  - Face draws the old mouth shrinking and the new one growing over 3 frames (scale 1→0.4, then 0.4→1), with brows interpolated by angle.
  - A key can add `!` (`[f, 'shock!']`) to snap.
  - The existing 2-frame blink at a swap stays for snaps only.

## R5. Body life and action accent
- **Breath**: squash `0.006·sin(2πt/(3.2–4.2 s))`, with a seeded period and phase.
- **Head**: bob ±1.5 px at the breath period. Nod: `headTilt` +4° over 4 frames on the speaker's emphasis words.
- **Weight shift** (in `liven`): hips slide ±6 rig units over 5–9 s, with the legs compensated (the `shiftW` maths moved into the kit). Skipped when the pose is seated (`legL.b < −45`), walking (a flag from `stepOf`), or carries `still: true`.
- **Accent** (in `liven`, for keys whose `who` matches):
  - wind-up: frames k−8..k−3, squash +0.035 and tilt −2·dir;
  - hit: frames k..k+2, squash −0.03;
  - settle: a damped oscillation over 8 frames.
  - `dir` is the facing.
  - Amplitudes scale with `opts.size` (default 1).
- **States**: `still: true` (frozen on purpose), `asleep` (breath only, slower) and `dizzy` (no darts) are read from the pose `expr` and flags.

## R6. Measuring acting rates (ours and the reference)
- **Decision**:
  - For each shot, a sheet of 24 frames at 12 fps from the 2 s around the shot's middle, at 480 px tiles. Ours comes from the render; the reference shot is the one the film follows (`follow.shots`).
  - The independent labeler (the `claude -p` pattern of `tools/filmcheck/labeler.py`, Read only, Opus through `config model`) returns per sheet:
    - per visible character, the number of frame-to-frame changes of the mouth shape, the eyes and brows (incl. blinks), the head, and the body or arms;
    - whether a mouth moves while words are heard.
  - Rates are changes per second.
  - Batches of 6 sheets per call.
- **Exact checks for ours** (`--probe`): the pure functions run in Node over the shot words and keys:
  - mouth open within 2 frames of each spoken word start (SC-002);
  - no 1 s window without a change, per visible named character (SC-003);
  - accent shape per key (SC-004).
- **Rationale**: like-for-like counting on both films (FR-012), with exact checks where we own the data.
- **Alternatives**: optical flow in face boxes. There are no face boxes for the reference, and it is noisy on flat colour.

## R7. Part-1 test render
- **Decision**:
  1. Copy master 2 to `out/coin-flip-final.master2.mp4` (a real copy, not a link).
  2. Turn on `withActing` in `films/coin-flip/episode/index.tsx` and add the names, `speak` and `who` data.
  3. Re-pass the self-check for S1–S60 if it is stale (the 11 points, looking at stills).
  4. `remotion fix coin-flip S1,…,S60`: GPU, splice by frame, audio kept.
  5. Cut 0–118.67 s with ffmpeg to `out/review/coin-flip-p1-v2.mp4`.
  6. Run `remotion acting coin-flip --shots S1-S60` for the sbs, flipbooks and rates.
  7. Send p1 (before), p1-v2 and the sbs.
- If the owner rejects, restore master 2 and remove `withActing`.
- **Rationale**: `fix` is the existing frame-exact splice. Cuts and audio stay identical (SC-006 / FR-013).
- **Checks**: run `pgrep -af "cli.py render"` first, launch with setsid nohup, use no timeout, and stop on a software fallback (exit 3).
