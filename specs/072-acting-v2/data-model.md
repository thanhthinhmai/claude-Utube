# Data model: Acting v2 (072)

## ActingData (passed to `withActing`; built from files the film already has)
| Field | Type | From |
|---|---|---|
| `fps` | number | timeline.json |
| `shots` | `{id, first, len}[]` | timeline.json |
| `words` | `{w, s, e, p}[]` (seconds) | episode/words.json |
| `keys` | `{[shot]: {word, frame, what, n?, who?}[]}` | episode.json `keys` (specs/067) + new optional `who` |
| `speak` | `{[shot]: {who, from, to}[]}` | episode.json `speak` (new, optional); `from`/`to` are word indexes in the shot's words (0-based, inclusive) |
| `narration` | `'off' \| 'hero'` | default from `references/<set>/profile/acting.json → narration_default`; film can override in episode.json `acting.narration` |
| `hero` | string | name of the main character (default `you`) |

Validation (checked by `remotion acting --probe`):
- every `speak[S].who` and `keys[S][].who` is a registered look name;
- `from ≤ to` and both lie inside the shot's word list;
- a shot listed in `speak` exists in the timeline.

## ShotWords (derived per shot, inside the context)
`{w, f0, f1, emph, n}`. `f0` and `f1` are shot-relative frames from the word's seconds minus the shot start. `emph` is a boolean (R4). `n` is the syllable estimate.

## Character identity
- `nameLook(look, name)` registers a look object under a name, in a `WeakMap` in the kit.
- `Hero` resolves its name from `pose.who`, else from its look, else from a tree-position seed (`useId`).
- The seed is `hash(name)` or `hash(useId)`.

## ActingState (per character per frame; pure output, never stored)
`{mouth: 0|0.5|1, blink: 0..1, dart: −0.35..0.35, brow: 0..1, mix: {prev, expr, u}, breath: number, bob: px, nod: deg, shift: rig units, accent: {squash, tilt}}`

## Pose additions (rig.tsx, all optional, absent = old behaviour)
- `who?: string`: the character's name.
- `still?: boolean`: frozen on purpose; no life motion.
- `walking?: boolean`: set by step helpers; skips the weight shift.

## Review outputs (`films/<f>/out/acting/`)
- `sbs.mp4`: reference | ours over the shot range, with the existing label bar.
- `flip-S12-k0.jpg`: 12 frames, k−10…k+12 every 2, for each key.
- `sheets/ours-S12.jpg`, `sheets/ref-v01_S028.jpg`: the 24-frame sheets.
- `rates.json`: `{shots: {S12: {ours: {mouth, face, pose, total}, ref: {...}, ratio, flag}}, summary: {...}}`, in changes per second.
- `report.md`: the table plus the flagged shots.
- `probe.json`: SC-002, SC-003 and SC-004 counts.

## Reference profile (`references/<set>/profile/acting.json`)
`{set, shots_measured, rates: {mouth, face, pose, total} (median, p25, p75), by_kind: {talk, react, action, wide}, narration_mouth_share, narration_default, measured_at}`
