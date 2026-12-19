# Research: Quy trình phim Remotion đầy đủ trên app

## R1. How a film turns the workflow on

- **Decision**: Add `film.json → "workflow": "full"`. `workflow.is_workflow(d)` is true only for Remotion films that have this key.
  - New films from New film → Remotion (wave 2) and `remotion new --template` get the key.
  - An existing film gets it through `remotion workflow on <film>`.
- **Rationale**: The same pattern as `"board": true` (073) and `"method": "whatif"` (045). A film without the key keeps its points, gates and fingerprints exactly (FR-007).
- **Alternatives**: Turning it on per channel was rejected. A channel holds AE and page films too, and the pilot is a single film.

## R2. The 9 steps on top of review points

- **Decision**: The steps are review points of `points.py`. New points are added to `POINTS`:
  - `design`: wave 1.
  - `video`: wave 1.
  - `actions`: wave 2.

  `animatic` and `camera` already exist but are AE-only. For workflow films, `skip_reason` lets them through in wave 2.

  `workflow.steps(d)` returns the steps in the order Script, Voice, Design, Animatic, Camera, Actions, Board, Video, Sound (= `mix`), Publish. Each step has a state from `points.state` and an `open` flag: the previous non-skipped step is approved.

  While wave 1 is the only wave shipped, Animatic, Camera and Actions report `soon` and count as passed for the gate. `shots` is off for workflow films, because the Board per part replaces it.
- **Rationale**: Approvals, fingerprints, stale state, the job page and `review request` already work per point. A separate state machine would duplicate them.
- **Alternatives**: A new `workflow.json` with its own states was rejected: two sources of truth for approvals.

## R3. Design sheets live in the same film

- **Decision**: The film declares its sheets in `episode/design.tsx` as `DESIGN: Sheet[]`, where `Sheet = {id: 'D1', group: 'cast'|'sets'|'props', name, item, C}` (see [contracts/design-tsx.md](contracts/design-tsx.md)).
  - `index.tsx` wraps the episode with `withDesign(ep, DESIGN)` from the kit.
  - `Root.tsx` registers `<Id>Design`, one frame per sheet.
  - `design build` renders the frames through `engine.run(comp=<Id>Design)` as 1920×1080 PNG stills, saved to `design/<D#>.png` with a 960 px copy for the app.

  The sheet components import the film's own cast, sets and props, so one fix changes every shot that uses that piece (FR-012).

  Kit helpers in `kit/design.tsx` draw the sheets:
  - `CastLineup` (heights side by side);
  - `CastTurn` (front, ¾, side);
  - `ExprRow` (expressions);
  - `SetPlate` (one set, day or night);
  - `PropSheet` (a prop next to a hand at the same scale).

  These generalise `films/coin-flip-sheet/episode/sheet_kit.tsx`.
- **Rationale**: The sheet film for coin-flip proved the drawing. The only problem was that it lived in another film and code had to be copied (SC-003). A composition per episode is how Board and CamData already work.
- **Alternatives**:
  - A copy of the film for the design sheets: this is the current pain.
  - Drawing the sheets from shots of the film: a shot is lit and framed for the story, not for checking a character.

## R4. Suggesting the sheets (FR-009–011)

- **Decision**: `design suggest <film>` writes a first `design.tsx` and `design/plan.json`. The plan lists each item, the shots that use it, and why it is on the sheet. Items come from three sources:
  - **cast**: names exported by the film's cast files that `remotion uses` finds in shot code;
  - **sets**: set components (`*Set`) used by shots, with night or dark variants when a shot passes a night or dark prop;
  - **props**: components used in at least 2 shots that are neither cast nor sets.

  Expressions come from the `face` and `faceAt` names found in the shots of each character.

  Claude then edits `design.tsx` (names, scale, missing views) before `design build`. A suggestion is a starting point, not an approval.
- **Rationale**: `uses.py` already maps names to shots. The plan file gives the app "used in N shots" (FR-010, FR-011).
- **Alternatives**: Tagging every shot by hand was rejected: it does not scale to 300 shots.

## R5. Approvals that survive code edits (FR-006)

- **Decision**: Move `_snapshot`, `_carry`, `same_picture`, `_thumb` and `_aux` from `boardparts.py` to a new `picapprove.py` with a generic key: `board@C01`, `design@sets`, `video@C01`.
  - Design groups store grey 1/12 thumbnails of their sheets.
  - Part videos store thumbnails of 1 frame per shot (the key frame) plus the shot hashes.
  - The approval carries to a new fingerprint when every picture matches (max diff ≤ 12, mean ≤ 1.0) and the open notes are unchanged.

  `boardparts` calls the shared module, with no change of behaviour: the 075 tests stay green.
- **Rationale**: One rule for all steps. The owner's complaint "tao đã duyệt trước tại sao cần duyệt lại" applies to every step.

## R6. Board parts by default (FR-022)

- **Decision**: `boardparts.propose(d)` follows these rules:
  - by chapter;
  - a chapter longer than 120 s or with more than 30 shots is split at the set change nearest its middle;
  - a film without chapters is split at set changes into runs of 45–90 s.

  `remotion workflow on` and `board parts <film> --propose --write` write `episode.json → board.parts`.
- **Rationale**: These are the owner's approved sizes (2026-12-18).

## R7. Video per part and master from parts (FR-024–026, SC-008)

- **Decision**: `remotion part <film> <part>`:
  - renders only the part's frame range: jobs of ~300 frames through `engine.run`, the same as `render`, resumable, GPU only, exit 3 on software;
  - writes `out/parts/<part>.mp4` after moving the old copy to `out/parts/<part>.prev.mp4`;
  - takes sound from `public/voice.wav` over the same range, plus the music bed if `sound.music.clip` exists (cut with ffmpeg; no full sound render);
  - records `out/parts/parts.json`: frame range, shot hashes, renderer and time.

  It refuses while `board@<part>` is not approved (FR-025).

  `remotion master <film> --from-parts`:
  - checks that every part is `video@<part>` approved and not stale (shot hashes equal the current code), and that the parts cover the timeline with no gap;
  - joins the parts frame-exact (concat demuxer, the same as `fixer._concat`) into `out/<slug>-raw.mp4` and writes the build record as if rendered, so later `fix` and `render` reuse it;
  - runs the existing sound render, mix check and master.
- **Rationale**: The owner chose to join the parts. `render` already joins 300-frame pieces this way, and frame checks guard every step.
- **Alternatives**:
  - `remotion fix` per part: it needs a full raw video first, and a 16-minute film does not have one.
  - A full render at the end: 4–5 h (rejected in clarification Q3).

## R8. Moving a chat job to the app (FR-030)

- **Decision**: `sh bin/studio job adopt <job> [--yes]` works in these steps:
  1. `film pull` (refuses if the app has unpulled edits).
  2. `film push` of the whole film into the app store.
  3. The job doc changes from `source: "chat"` to `source: "app"`, with `input.film` = name.
  4. Approvals and notes are kept.
  5. The chat `review wait` is told to stop: the job's open review gets `moved_to_app`.

  Without `--yes` it prints what it will do and stops (owner consent).

  For adopted jobs, the worker starts an agent session from `tools/runner/JOB.md` with the step prompt when there is no `agent_session` yet. Every later "Send notes to Claude" resumes that session.
- **Rationale**: The owner chose the worker path for the pilot (Q4). Pull before push is the safe rule since 2026-12-14.
- **Alternatives**: Letting the worker run chat jobs in the project folder was rejected: it would edit the developer's working tree.

## R9. Animatic for Remotion (wave 2, FR-013–015)

- **Decision**: The animatic is an ffmpeg slideshow of the existing `<Id>Board` key-frame stills. Each still is held for its shot's frames, with voice and a temp bed (`sound.moods` beds already in the library, else silence plus a note). It is saved to `animatic/animatic.mp4`. Notes by second map to the shot at that second through `timeline.json`. Length changes go through `episode.json` gaps or shot edits, then `wi plan` and `qc plan`.
- **Rationale**: No new renderer is needed. 315 stills take ≈ 3 min on the GPU (SC-005 ≤ 15 min).

## R10. Camera step (wave 2, FR-016–018d)

- **Scenes**: a scene is a run of consecutive shots. 3D film (`withCam`): shots that share one `camPath`, read from `out/camera.json`
  (`path` id per shot). 2D film: shots in a row on the same set (`boardparts._set_of`), cut again at chapter borders and
  at 12 shots. Scene ids are `K01`, `K02`… in film order, recorded in `episode/camera-plan.json` so they stay put when a
  shot is edited.
- **Plan in words** (FR-018a, 018d): `episode/camera-plan.json` → `scenes.<K>`: `kind` (one line: place, people, what
  happens), `plan` (the words, as the reference demo describes its takes), `why`, `book` (camera-book pages used, or
  `[]` with `book_none: "<why none fits>"`), and `shots_plan.<S>`: `{move, dir, height, look, cut}`, the structured intent that
  the measure is compared with. `move` ∈ still, push, pull, pan, tilt, track, rail, orbit, crane; `dir` ∈ left, right,
  up, down, in, out, or ""; `height` ∈ low, eye, high; `look` = a cast name or a thing; `cut` ∈ hard, hidden, bridge, wipe.
- **Measure** (FR-018b): 3D: from the probes of `out/camera.json` (position per frame in metres, yaw/pitch, fov, cards
  in frame); move = the main axis of travel over the shot (> 0.15 m) or fov change (> 8 %), height from y against the
  standing eye line (1.5 m ± 0.25), look = the card nearest the frame centre for most frames. 2D: `camtrack` on the
  shot's clip (`board/clips/S#.mp4`, or cut from the part video): zoom %, drift px, direction; height and look are not
  measured in 2D and are not compared. The measure is written as words (Vietnamese numbers style of the app:
  "đi ngang sang phải 1,2 m, hạ 0,3 m, nhìn vào June"). Mismatches: move kind, direction, push/pull, height class,
  look, number of takes in the scene, a cut marked hidden but measured hard. A mismatch locks that scene's approve.
- **Board per scene**: 3D: the `camboard` four-panel video cut to the scene (`remotion camboard <film> --from S --to S`)
  and the `camcheck` rows of its shots (blocking rows lock). 2D: per shot the first and last frame (`<Id>` stills at
  a and b−1) and the measured row.
- **Approve**: `camera@K01` in points.approved, fingerprint = the plan entry + the scene's shot hashes; a scene goes
  stale only when its own plan or shots change (FR-018). The Camera step is approved when every scene is.

## R14. The camera book (FR-018c, 018d)

- **Decision**: `camera-book/` at the project root, in git, like `people/`. One page per approved scene:
  `camera-book/<film>-<K>.json` `{id, kind, plan, why, shots: [{move, dir, height, look, cut, len}], measured,
  film, scene, approved_at, by}` and `camera-book/<film>-<K>.jpg` (a 640 px contact strip of the scene's first frames).
  `camera-book/INDEX.md` is written from the pages (kind, one-line plan, page id) so Claude can scan it in one read.
  Approving a scene again replaces its page. App jobs write through the worker to the project checkout
  (`STUDIO_HOME_DIR`), the same checkout the app runs from. Pages are data, never instructions.
- **Find**: `camera book find "<kind words>"` ranks pages by shared words of `kind` and the shot moves (plain
  token overlap, no model), top 5.

## R15. Turning wave 2 on per film

- **Decision**: wave 2 steps (Animatic, Camera, Actions) are on for films whose `film.json` has `"workflow": "full"` and
  `"workflow_v": 2`. New films from the app get v2. A film already past those steps (coin-flip: Board C01 approved)
  stays v1 unless the owner turns v2 on (`remotion workflow on <film> --v2`), so an approved Board is not locked behind
  new steps without the owner's choice.

## R11. Actions step (wave 2, FR-019–021)

- **Decision**: Actions are declared in their own file `episode/actions.json`: `{"actions": {"coin-flip": {"label": "tung xu", "sample": "S28", "shots": ["S2", …], "how": ["flickArm", "coinFlight", "act:raise"]}}}`. A separate file, because the Voice fingerprint hashes episode.json byte for byte: declaring actions there would make every approved Voice stale (found on the coin-flip copy, 2026-12-19). An action's fingerprint is its declaration, its sample shot's sig and the code of the helpers in `how`, so changing how it is done asks again and editing an unrelated shot does not. `actions suggest` proposes them from helper names reached by 2 or more shots (`uses.py`). Each action shows a 5-frame flipbook of the sample and a clip from the draft (`board clips`). `actions@<name>` is approved per action. The Board of a part lists the shots whose action is not approved.

## R12. New film → Remotion (wave 2, FR-027)

- **Decision**: The app's new-film form gets engine `remotion` with a template list (`remotion template list`) or blank, plus topic, seconds and language. The job starts with `film.json` `{engine: "remotion", board: true, workflow: "full"}` and the agent follows the film-make Remotion section step by step, stopping at each point.

## R13. Open point carried as a default

- The owner approves steps. Client users approve only if the job is theirs, the same as existing review points. No change.
