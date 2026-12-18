# Data model: Quy trình phim Remotion đầy đủ trên app

All data lives in files inside the film folder. The app job docs stay in the studio store as they are today.

## Workflow flag (`film.json`)

| Field | Type | Rule |
|---|---|---|
| `workflow` | `"full"` or absent | Absent: the film behaves as before (FR-007). Only for `engine: "remotion"` |

## Step (computed, `workflow.steps(d)`)

| Field | Type | Values |
|---|---|---|
| `id` | str | `script`, `voice`, `design`, `animatic`, `camera`, `actions`, `board`, `video`, `mix`, `publish` |
| `label` | str | Script, Voice, Design, Animatic, Camera, Actions, Board, Video, Sound, Publish |
| `state` | str | `not_reached`, `ready`, `waiting`, `approved`, `stale`, `rejected`, `skipped`, `soon` (wave 2 not shipped) |
| `open` | bool | Every earlier step is `approved`, `skipped` or `soon` |
| `items` | list | Per-item states for steps approved in pieces: the design groups, parts, scenes (wave 2) and actions (wave 2) |

Step transitions per item: `not_reached → ready → waiting → approved`, then `approved → stale` when the item's pictures change. A notes round on an item moves it `waiting → rejected`, and resending it moves it `rejected → waiting`.

## Approval record (`checks.json → reviews.approved["<point>@<item>"]`)

| Field | Type | Rule |
|---|---|---|
| `fingerprint` | str | The item's fingerprint when it was approved |
| `at`, `by`, `source` | str | The same as today's points |
| `carried_at` | str | Set when the approval moved to a new fingerprint because the pictures matched (R5) |

Keys:
- `design@cast`, `design@sets`, `design@props`
- `board@<part>` (075, unchanged)
- `video@<part>`

A step is approved when every one of its item keys is approved and not stale.

## Picture snapshot (`<step dir>/.approved/<key>.json`)

| Field | Type | Rule |
|---|---|---|
| `fingerprint` | str | The fingerprint at approval |
| `aux` | str | Hash of the item's checks and open notes |
| `pics` | {name: base64} | Grey 1/12-scale raw thumbnails. Design: one per sheet. Video: one per shot key frame |
| `size` | {name: [w, h]} | |
| `no` | str | The last fingerprint that did not match (cached refusal) |

## Design sheet (`episode/design.tsx` → `DESIGN`, mirrored in `design/plan.json`)

| Field | Type | Rule |
|---|---|---|
| `id` | str | `D` + number, unique, in order |
| `group` | str | `cast`, `sets` or `props` |
| `name` | str | Shown on the app ("Kitchen (night)", "June: turn") |
| `item` | str | The cast, set or prop code name it shows (`KitchenSet`, `JUNE`, `Quarter`) |
| `uses` | [shot ids] | From `design suggest`. A prop needs ≥ 2 shots (FR-011) |
| `variant` | str? | `day`, `night`, `dark`, `front`, `three_quarter`, `side`, `expressions`, `lineup` |

## Design build row (`design/design.json → sheets.<D#>`)

| Field | Type | Rule |
|---|---|---|
| `png`, `small` | path | `design/D#.png` (1920×1080) and `design/small/D#.jpg` (960) |
| `src_sha` | str | Hash of the sheet's component and what it reaches (the same hashing as shot hashes) |
| `built_at` | str | |

A group's fingerprint is the hash of the sorted `src_sha` values of its sheets and its open notes.

## Design notes (`design/notes.json`, `pins.Book`)

The same as Board notes:
- `id`, `sheet`, `x`, `y` (percent), `text`, `images` (≤ 4, in `design/note-images/`), `by`, `at`, `reply`, `done`;
- `rounds`.

## Part (`episode.json → board.parts`, 075)

Unchanged. `{"C01": "S1-S31", …}`, contiguous and covering the timeline. `boardparts.propose(d)` follows R6.

## Part video (`out/parts/parts.json → parts.<part>`)

| Field | Type | Rule |
|---|---|---|
| `video` | path | `out/parts/<part>.mp4`. Its frame count equals `to − from + 1` |
| `prev` | path? | `out/parts/<part>.prev.mp4`, exactly one previous copy |
| `from`, `to` | int | Frame range of the part (inclusive) |
| `shot_hashes` | {S#: hash} | The code hash of each shot at render time |
| `renderer` | `gpu` | Software is refused (exit 3) |
| `rendered_at` | str | |

A part video is stale when any shot hash differs from the current code. Master from parts refuses a stale or missing part (FR-026).

## Part video notes (`out/parts/notes.json`, `pins.Book` keyed by part)

| Field | Type | Rule |
|---|---|---|
| `part` | str | |
| `t` | float | Second inside the part. The shot is derived from the timeline at save time and stored as `shot` |
| `x`, `y`, `text`, `images` | | The same as Board notes |

## Adopted job (studio job doc)

| Field | Change |
|---|---|
| `source` | `chat` → `app` |
| `input.film` | Set to the film name (the app store copy) |
| `adopted_at`, `adopted_from` | New. `adopted_from` = the project film path |
| `agent_session` | Absent until the worker starts the first session (R8) |

## Wave 2 (designed, not built in wave 1)

- `episode.json → actions.<name>`: `{sample, shots[], how}`. The approval key is `actions@<name>`.
- `camera@<scene>`: a scene is a run of shots on one `camPath` (3D), or a chapter (2D).
- `animatic/animatic.mp4`, `animatic/notes.json`. Notes are mapped to shots by second.
