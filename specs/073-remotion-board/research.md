# Research: Board for Remotion films

## R1 Flipbook drawing
- **Decision**: 5 frames per shot at shares 0.08, 0.3, 0.5, 0.7, 0.92 of the shot (`board_frames` in `episode.json → board.frames` may set 4–6), drawn at 480 px wide through the existing `remotion frames` job (GPU Chrome stills), tiled left→right in one strip `board/S#.jpg` (2400×270 for 16:9) with a thin frame number under each tile.
- **Rationale**: the p1 trial drew 300 frames in ~4 min on the GPU, inside SC-001; one row reads like the motion grids the owner already reviewed in chat.
- **Alternatives**: one key frame like AE (misses motion errors: coin without a hand); short video clips (needs render, slower, no pins).

## R2 Freshness and shared parts
- **Decision**: a shot's Board `src_sha` is the What If self-check signature (`selfcheck.sigs`: shot code + helper declarations it reaches + its frame range + `parts.tsx`/`index.tsx` hash). `board build` with no shots redraws every shot whose sig changed and prints which part reached them (`remotion uses` for named parts).
- **Rationale**: the sig already tracks helper files per shot (specs/054), so a change to `Bed` in k01.tsx reaches every shot that calls it across chapters (SC-005) with no new tracking.
- **Alternatives**: hashing images (needs drawing first); per-file mtimes (misses helper reach).

## R3 Check items
- **Decision**: for Remotion the items are the 11 What If points (`read, sizes, light, pop, depth, full, perspective, acting, continuity, text, ours`) plus 4 physical points: `contact` (sitting/standing/leaning bodies touch what holds them), `cause` (an object moves only when a hand, body or force moves it), `task` (work done the real way: washing, writing, flipping), `place` (furniture and fixtures where they belong in the room). Blocking: the 4 physical + `perspective, full, continuity, acting, ours`; reminders: `read, sizes, light, pop, depth, text`. A recorded result for one of the 11 is written through to `selfcheck.json` with the same sig.
- **Rationale**: one check list per shot, the existing render gate (selfcheck) stays the source for the 11 points; no double work.
- **Alternatives**: separate selfcheck and Board check (two places to tick the same thing).

## R4 Point and gate
- **Decision**: `board` is a valid point for Remotion films; on by default only for films whose `film.json` has `"board": true` (written by `remotion new`); old films turn it on with `points <film> on board`. `remotion render` and `remotion fix` refuse when the point is on and the Board is not approved or any named shot changed since approval (stale); owner exemption: `qc except <film> <S#|*> board --reason`.
- **Rationale**: FR-012 and SC-006: old films keep their behaviour.

## R5 Notes round
- **Decision**: reuse the AE Board notes (`board/notes.json` via pins, lot per job, `review request --kind board`, "revise" sends a job). The worker's Board-notes prompt gets a Remotion variant: edit the shot code in `episode/`, `board build <film> <shots>`, `board check`, reply each note, never render.
- **Rationale**: FR-007/008 already met by the AE flow; only the instructions differ.

## R6 App
- **Decision**: `filmsteps.board_block` drops the AE-only test; rows carry `chapter`, `start`, `len`, `line` (from timeline + shot-words). The panel groups by chapter and shows the strip; pins are in percent of the strip, as for AE stills.
