# CLI contract (wave 1)

Exit codes follow the studio:
- 0: ok.
- 1: checks not passed. Something was written, and the reason is printed.
- 2: bad input. Nothing was written.
- 3: GPU or engine missing, or the render fell back to software. Stop and tell the user.
- 4: the base changed. Pull or read again.

## `sh bin/studio remotion workflow on <film> [--from <sheet film> --map <Part>=<group>,…] [--parts propose|keep]`
- Remotion films only. Otherwise exit 2: "not a Remotion film".
- What it does:
  1. Writes `film.json → "workflow": "full"`.
  2. Turns points on: `design`, `board`, `video`. Turns `shots` off.
  3. Leaves the existing `script` and `voice` approvals as they are.
- `--parts propose` writes `board.parts` from `boardparts.propose` when the film has none. `keep` (the default when parts exist) does not touch them.
- `--from` + `--map`: builds the Design stills, then compares each mapped group with the sheet film's approved snapshot of `<Part>`.
  - Matching pictures copy the approval (`source: "carried from <sheet film>"`).
  - A group that does not match stays `ready`, and the sheets that differ are printed.
- Output, one line per step and its state, e.g. `Design · sets: approved (carried from coin-flip-sheet, 20/20 pictures match)`.
- `remotion workflow off <film>` removes the flag. It is refused while a step is `waiting`.

## `sh bin/studio design suggest <film> [--write]`
- Prints cast, sets and props, each with the shots that use it, the expressions found, and the night/dark variants.
- `--write` creates `episode/design.tsx` and `design/plan.json`. It refuses (exit 2) to overwrite an existing `design.tsx` unless `--force` is given.

## `sh bin/studio design build <film> [D3,D7] [--group cast|sets|props]`
- Type-checks, then renders `<Id>Design` frames on the GPU. Writes `design/D#.png`, `design/small/D#.jpg` and `design/design.json`.
- With no sheets named, it builds only the sheets whose `src_sha` changed, and prints `= D2 unchanged`.
- It prints the groups whose approval was kept by picture compare, and the ones that became `stale`.

## `sh bin/studio design status <film>`
- Prints each group: state, sheets, open notes, round.

## `sh bin/studio design note list|add|reply|remove <film> …`
- Mirrors `board note`. `add <film> D4 "text" [--at x,y] [--image file]…`. `reply <film> <id> --text "…" [--done] --base <b>`.
- `list` prints `picture:` paths.

## `sh bin/studio design send <film> [--group g]`
- Starts a new round for the groups with changes, then `review request --kind design` sends it.

## Approving
- Approving is only done by the owner, on the app (`point approve <film> design@sets --source ui`) or in chat with `--source chat` after the owner says so.
- Claude never approves. In a job, `point approve` for `design@*` and `video@*` is refused (exit 2), the same as other points.

## `sh bin/studio board parts <film> --propose [--write]`
- Proposes parts by R6 and prints part, shots, seconds and set changes. `--write` stores them. It refuses while a part is approved, unless `--force` is given.

## `sh bin/studio remotion part <film> <part> [--force]`
- Exit 1 "Board of C01 is not approved" unless `board@<part>` is approved (FR-025).
- Renders the part's frames on the GPU (exit 3 on software). Writes `out/parts/<part>.mp4`, keeps one `.prev.mp4`, updates `parts.json`, and cuts `board/clips` for its shots.
- Prints frames, seconds, time taken and path.
- With nothing changed since the last part video (same shot hashes), it prints `= C01 unchanged` and exits 0 unless `--force` is given.

## `sh bin/studio video note list|add|reply|remove <film> …`
- `add <film> C01 "text" --t 12.4 [--at x,y] [--image f]`. The shot is derived from `t`.

## `sh bin/studio remotion master <film> --from-parts`
- Exit 1 listing each part that is missing, stale, or not approved for video.
- Joins the parts into `out/<slug>-raw.mp4` and checks the frames equal the timeline total. Then it renders the sound (existing path), runs `mixcheck` and master, and writes `out/<slug>-final.mp4` (a new file) and `report.json`.

## `sh bin/studio job adopt <job> [--yes]`
- Only for `source: "chat"` film jobs while the app runs. Without `--yes` it prints the plan and exits 1.
- With `--yes` it runs `film pull`, then `film push`, then flips the job to the app and marks the open review `moved_to_app`.
- Exit 4 when the app has unpulled edits and the pull did not take them.

## Wave 2: Camera (R10, R14)

- `sh bin/studio remotion camera scenes <film> [--write]`: propose the scenes (3D: by camPath; 2D: by set, chapter,
  ≤ 12 shots); `--write` adds the missing ones to `episode/camera-plan.json` with empty words. Exit 1 when shots are
  missing from or doubled in the plan.
- `sh bin/studio remotion camera measure <film> [K03,K04]`: measure the scenes (3D probes, 2D clips) into
  `camera/measure.json`, print the words and the mismatches; exit 1 on a mismatch or a missing plan.
- `sh bin/studio remotion camera status <film> [--json]`: per scene: plan, measure, mismatches, camcheck, state.
- `sh bin/studio remotion camera send <film>`: a new round for the scenes with changes (refused while a scene has no
  plan or has a mismatch).
- `sh bin/studio remotion camera note list|add|reply|remove <film> …`: notes per scene (`pins.Book`).
- Approving: `camera@K03` through the app's "Approve K03" (op `rmcam-approve`), the owner only; the Camera review
  closes when every scene sent is approved.
- `sh bin/studio camera-book list|show <id>|find "<words>"|index`: read the book; pages are written only by an approval.
