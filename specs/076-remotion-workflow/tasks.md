---
description: "Tasks for spec 076: full Remotion workflow on the app"
---

# Tasks: Quy trình phim Remotion đầy đủ trên app

**Input**: specs/076-remotion-workflow/ (plan.md, spec.md, research.md, data-model.md, contracts/, quickstart.md)

**Tests**: The project runs 5 suites before every PR, so each story has test tasks in the existing unittest suites.

**Waves**:
- **Wave 1** (this PR): Phases 1–6.
- **Wave 2** (next PR): Phase 7, kept here so the design stays whole.

## Format: `[ID] [P?] [Story] Description`

---

## Phase 1: Setup

- [ ] T001 Rebase branch `076-remotion-workflow` onto main once PR #93 is merged, and re-run `sh tests/remotion/run.sh` to confirm a green start

---

## Phase 2: Foundational (blocks every story)

- [x] T002 Create `tools/filmcheck/picapprove.py`. Move `_thumb`, `same_picture`, `SCALE`, `TOL_MAX`, `TOL_MEAN`, `_snapshot` and `_carry` out of `tools/filmcheck/boardparts.py` and make them generic:
  - `snapshot(d, key, pics: {name: path}, aux)` and `carry(d, key, pics, aux, fp) -> bool`.
  - Snapshots are stored under `<dir>/.approved/<safe key>.json`.
  - Approvals are restamped through `points._save`.
- [x] T003 Make `tools/filmcheck/boardparts.py` call `picapprove`. Its behaviour and file paths stay the same (`board/.approved/<part>.json`), and `tests/remotion/test_board_parts.py` passes unchanged except for imports.
- [x] T004 [P] Add `tests/filmcheck/test_picapprove.py`: identical pictures carry, a 3 px line refuses, changed aux refuses, and a refusal is cached in `no`.
- [x] T005 Create `tools/filmcheck/workflow.py`:
  - `is_workflow(d)`: `film.json → workflow == "full"` and the film is a Remotion film.
  - `STEPS` order and labels (data-model "Step").
  - `steps(d, pending)`: state, `open`, items.
  - `WAVE2 = {"animatic", "camera", "actions"}`: these report `soon` until wave 2.
  - `next_step(d)`.
- [x] T006 Extend `tools/filmcheck/points.py`:
  - Add `"design"` and `"video"` to `POINTS` and `STEP`.
  - `skip_reason`: `design` and `video` are skipped unless `workflow.is_workflow`.
  - `_with_ae`: workflow films turn on `design`, `board` and `video`, and drop `shots`.
  - `state()` for `design`/`video` is per item: all items approved means `approved`, any stale means `stale`.
  - `fingerprint()` delegates to `design.fingerprint` and `partvideo.fingerprint`.
  - `gate()`: Board waits for Design, `remotion part` waits for `board@<part>`, and mix waits for every `video@<part>`.
  - Old films: no change (FR-007).
- [x] T007 Add `"design"` and `"video"` to `POINT_KINDS` and `KINDS` in `tools/studio/studio/reviews.py`, and approve per item (`design@<group>`, `video@<part>`) in `point_decision`, as `board@<part>` does.
- [x] T008 [P] Add `tests/remotion/test_workflow.py`:
  - An old Remotion film has the same `points.status` as before (snapshot of keys and states).
  - A workflow film lists 10 steps in order.
  - Design blocks Board.
  - Wave-2 steps are `soon` and do not block.
  - `shots` is off.

**Checkpoint**: the 075 suites are green and `workflow.steps` works on a fixture film.

---

## Phase 3: User Story 1 — Design in the same film (P1) 🎯 MVP

**Goal**: Cast, Sets and Props sheets are drawn from the film's own code and approved per group on the app.

**Independent test**: quickstart §2 and §3.

- [x] T009 [P] [US1] Create `tools/remotion/kit/design.tsx`. Generalise `films/coin-flip-sheet/episode/sheet_kit.tsx` into:
  - the `Sheet` type;
  - `CastLineup`, `CastTurn` (front, ¾, side), `ExprRow`, `SetPlate` (`night` | `dark`), and `PropSheet` (a hand at the same scale);
  - `withDesign(ep, sheets)`.

  It follows contracts/design-tsx.md.
- [x] T010 [US1] Register `<Id>Design` in `tools/remotion/root/Root.tsx` when the episode carries `design` (durationInFrames = number of sheets, frame i = sheet i). Without `design` nothing changes, and the bundle key is unchanged for old films.
- [x] T011 [US1] Create `tools/filmcheck/design.py`:
  - `plan(d)` reads `design/plan.json`.
  - `sheets(d)` reads the ids, groups and names. It parses `design.tsx` the way `film.py` parses shots, or reads them from a JSON dump the build writes.
  - `src_sha` per sheet, reusing the shot-hash reach of `tools/remotion/film.py` (`_reach`).
  - `build(d, ids, say)`: renders through `engine.run(comp=<Id>Design)` and writes `design/D#.png`, `design/small/D#.jpg` and `design/design.json`. It rebuilds only changed sheets and exits 3 on software.
  - `fingerprint(d, group)`.
  - `NOTES = pins.Book("design/notes.json", "sheets")`, with notes and images like `board.py` (`design/note-images/`).
  - `approve(d, group)`: snapshot through `picapprove`, one picture per sheet.
  - `state(d, group)`: carry through `picapprove`. A sheet added after approval leaves the group `ready`, with only the new sheets marked `new`; old sheets keep their approved mark (spec Edge Cases).
  - `send(d, groups)`: rounds.
- [x] T012 [US1] Add `design suggest` in `tools/filmcheck/design.py`. It uses `tools/remotion/uses.py` to list cast names, `*Set` components with night/dark variants, props used in ≥ 2 shots, and expressions per character (data-model "Design sheet"). `--write` writes `episode/design.tsx` and `design/plan.json`, and refuses to overwrite without `--force`.
- [x] T013 (as `tools/filmcheck/workflowcli.py`, with `video` and `workflow`) [US1] Create `tools/filmcheck/designcli.py` with `design suggest|build|status|note list|add|reply|remove|send` per contracts/cli.md, and register it in `tools/filmcheck/cli.py` and `bin/studio` help.
- [x] T014 [US1] Add `design_block(d, pending)` and `workflow_block(d, pending)` in `tools/studio/studio/filmsteps.py` (contracts/api.md "Job view"), and add them to `view()`.
- [x] T015 (approve and notes go through edit actions `design-approve|design-note-add|design-note-remove`, like the Board; one picture route `POST /jobs/{id}/{design|video}/notes/images`) [US1] Add the design routes in `tools/studio/studio/server.py`: notes, images, delete, approve (refused when the step is not open or the group is waiting) and send. Add the paths to the `donesofar.ALLOWED` patterns in `tools/studio/studio/donesofar.py`.
- [x] T016 [US1] In `tools/studio/studio/web/app.js`, add:
  - a step bar with 9 steps and states, for workflow films only;
  - a Design panel with three playlists (Cast, Sets, Props) that reuses the 075 strip and playlist, pins with pictures, Copy notes / Copy picture, and "used in N shots";
  - Approve per group and Send notes to Claude.

  Add the styles in `tools/studio/studio/web/style.css`.
- [x] T017 [US1] Add the `design` resume prompt in `tools/runner/worker.py` (contracts/api.md "Worker resume prompts"). Groups without notes must stay approved.
- [x] T018 [P] [US1] Add `tests/remotion/test_design.py`:
  - suggest on a fixture film;
  - build writes stills (fake draw), and only changed sheets rebuild;
  - group fingerprint;
  - approve, then carry on a no-op edit and stale on a picture change;
  - notes with images.
- [x] T019 (API tests done; the JS check is the type check plus the Playwright run of T035) [P] [US1] Add `tests/ui/test_workflow_api.py` (design block, notes, approve refused while closed, send) and a JS test of the step bar and Design panel in `tests/ui/js/`.

**Checkpoint**: Design works alone on wf-demo (quickstart §2–3).

---

## Phase 4: User Story 2 — Board and Video per part (P1)

**Goal**: Parts are proposed by chapter. Each part has a Board, then a Video with sound and a previous version. The master is joined from the parts.

**Independent test**: quickstart §4.

- [x] T020 [US2] Add `propose(d)` in `tools/filmcheck/boardparts.py` (research R6): chapters, splits over 120 s or 30 shots at the set change nearest the middle, and 45–90 s runs for films without chapters. Wire `board parts --propose [--write] [--force]` in `tools/filmcheck/boardcli.py`.
- [x] T021 [US2] Add `render_part(doc, part, log)` in `tools/remotion/fixer.py` (research R7):
  - 300-frame jobs over the part range through `engine.run`, joined with `_concat`;
  - the frame check;
  - sound = `public/voice.wav` (+ music bed) over the range, through ffmpeg;
  - `out/parts/<part>.mp4`, with exactly one `.prev.mp4`;
  - `out/parts/parts.json` with shot hashes;
  - exit 3 on software.
- [x] T022 [US2] Create `tools/filmcheck/partvideo.py`:
  - `state(d, part)` (missing/ready/stale/approved), `fingerprint`, and `stale_shots`;
  - `NOTES = pins.Book("out/parts/notes.json", "parts")` with `t`, where the shot is derived from the timeline;
  - `approve` with a snapshot of the key frames through `picapprove`;
  - `gate(d, part)`, which checks `board@<part>` (FR-025).
- [x] T023 [US2] Add `remotion part <film> <part> [--force]` in `tools/remotion/cli.py` (`= unchanged` skip, clips for its shots), and `video note …` in `tools/filmcheck/` (contracts/cli.md).
- [x] T024 [US2] Add `master_from_parts(doc)` in `tools/remotion/fixer.py` and `remotion master <film> --from-parts`:
  - it refuses missing, stale or unapproved parts, and gaps;
  - it joins the parts into raw, writes the build record, then runs the existing sound render, `mixcheck` and master.
- [x] T025 [US2] Add `video_block` in `tools/studio/studio/filmsteps.py`, plus the video routes (notes, approve, render as an edit action, send) in `tools/studio/studio/server.py`, and the `out/parts/…` patterns in `donesofar.py`.
- [x] T026 [US2] Add a Video-per-part panel in `tools/studio/studio/web/app.js`:
  - a parts playlist;
  - a player with sound and a "previous version" toggle;
  - "Add note at this second" (pin on the paused frame, pictures);
  - the stale-shots warning;
  - Render part, Approve and Send notes.
- [x] T027 [US2] Add the `video` resume prompt in `tools/runner/worker.py`. It fixes shots at the noted seconds, runs `board build`, then `remotion part`, answers every note and never approves.
- [x] T028 [P] [US2] Add `tests/remotion/test_partvideo.py`:
  - `propose` sizes on a synthetic timeline;
  - the part gate waits for the Board;
  - render_part with a fake engine writes the video and prev and checks frames;
  - stale after a code change;
  - master_from_parts refuses a gap or a stale part and joins frame-exact (lavfi fixtures).
- [x] T029 (Video block covered in test_partvideo and the API test of T019; JS check as T019) [P] [US2] Add the video block and routes tests to `tests/ui/test_workflow_api.py`, and a JS test of the Video panel.

**Checkpoint**: on wf-demo, part P1 has a Board, then a Video, and the master is joined from the parts.

---

## Phase 5: FR-030 and FR-028 — move a chat job and coin-flip

- [x] T030 Add `job adopt <job> [--yes]` in `tools/studio/studio_cli.py` and `tools/filmcheck/appsync.py` (research R8):
  - plan print;
  - pull, then push;
  - the job doc goes to `source: "app"` with `input.film`, `adopted_at` and `adopted_from`;
  - the open review is marked `moved_to_app`;
  - exit 4 on unpulled app edits.
- [x] T031 In `tools/runner/worker.py`, an adopted job with no `agent_session` starts a fresh agent session from `tools/runner/JOB.md` with the step prompt. Later rounds resume it.
- [x] T032 Add `remotion workflow on|off <film> [--from F --map P=g,… --parts propose|keep]` in `tools/remotion/cli.py` (contracts/cli.md). It carries approvals by picture from the sheet film's `board/.approved/<Part>.json` to `design@<group>`.
- [x] T033 [P] Add tests: `tests/ui/test_adopt.py` (plan without `--yes`, flip, `moved_to_app`, refusal on unpulled edits) and the `workflow on --from` carry in `tests/remotion/test_workflow.py`.

---

## Phase 6: Polish (wave 1)

- [x] T034 [P] Update the docs:
  - the "Quy trình đầy đủ trên app" section in `.claude/skills/film-make/SKILL.md`;
  - `tools/remotion/CLAUDE.md`;
  - the Remotion bullet of `CLAUDE.md` (specs/076);
  - the Remotion guide article under `docs/guide/` (`tests/online/test_guide.py` must pass);
  - `apidocs` and `specs/003-studio-ui/contracts/api-v1.md` for the new routes.
- [ ] T035 Run all suites: `sh tests/run.sh`, `tests/filmcheck`, `tests/remotion`, `tests/ui`, `tests/online`. Then do a Playwright check on a throwaway studio (ports 18850–18859): step bar, Design panel and Video panel, with no page errors.
- [ ] T036 Real pilot (only with the owner's consent at each step):
  1. `remotion workflow on coin-flip --from coin-flip-sheet --map Characters=cast,Sets=sets --parts propose`.
  2. `job adopt` (ask first).
  3. Props sheets, then owner review.
  4. Board C01, then `remotion part coin-flip C01`, then owner review.

  Record the timings for SC-002, SC-003 and SC-006.
- [ ] T037 Check the result against the spec (SC-001–SC-008, wave 1 subset), then commit only the named files and open the PR.

---

## Phase 7: Wave 2 (separate PR, after wave 1 is merged)

- [X] T038 [US3] Animatic for Remotion (research R9):
  - `remotion animatic <film>`: Board key-frame stills held per shot, voice and temp bed → `animatic/animatic.mp4`;
  - notes by second mapped to a shot;
  - an app panel;
  - a worker prompt;
  - `skip_reason` lets `animatic` through for workflow films;
  - tests.
- [X] T039 [US4] Camera step (research R10, R14), split:
  - [X] T039a `tools/filmcheck/rmcamplan.py`: `camera-plan.json` load/check (FR-018a: words limits, enums, every shot in exactly one scene), `scenes()` proposal (3D by camPath from out/camera.json, 2D by set + chapter + ≤ 12 shots), `write_missing`.
  - [X] T039b `tools/filmcheck/rmcammeasure.py`: 3D measure from camera.json probes; 2D measure with `camtrack` on board clips (cut them when missing); words in Vietnamese; `mismatch()` per FR-018b; `camera/measure.json`.
  - [X] T039c `tools/filmcheck/rmcamera.py`: state per scene (not_reached/ready/waiting/approved/stale), fingerprint (plan entry + shot hashes), `approve(scene)` with picture/plan snapshot, `approve_clean`, `gate`, `overall`, notes (`pins.Book` → `camera/rmnotes.json`), `send`, `notes_summary`; points.py delegates the `camera` point of a workflow-v2 film to it.
  - [X] T039d `tools/filmcheck/camerabook.py`: pages under `camera-book/` (R14), written on approval (replace on re-approval), `INDEX.md`, `find` by token overlap; CLI `camera-book list|show|find|index`.
  - [X] T039e CLI `remotion camera scenes|measure|status|send|note` (cmd_rmcam in tools/filmcheck/workflowcli.py, wired in remotion cli.py and bin/studio dispatch); also `remotion part` waits for the part's camera scenes (`rmcamera.gate_shots`).
  - [X] T039f App: `filmsteps`/`donesofar` camera block for workflow films (scenes, plan words, measured words, mismatches, camcheck rows, first/last stills or camboard clip), panel in app.js (scene list, Claude's plan beside the measure, mismatches in red, notes, "Approve K03"), op `rmcam-approve` / `rmcam-note-add|remove` in edit.py, review close rule like the Board parts.
  - [X] T039g Worker prompts: on the Camera step read `camera-book/INDEX.md` (+ `camera-book find`) before writing plans; after notes, fix camera or words, measure, send; approve message moves on to Actions/Board.
  - [X] T039h Tests: plan check, scenes split, 3D/2D measure on fixtures, mismatch, approve → book page (replace), stale only on own scene, app API block, UI smoke.
- [X] T043 R15: `workflow_v: 2` gate in `workflow.py` (WAVE2 "soon" unless v2), `remotion workflow on <film> --v2`, New film sets v2. Tests.
- [X] T040 [US5] Actions step (research R11):
  - `episode/actions.json` (its own file, so declaring actions never makes Voice or Shots stale);
  - `actions suggest`;
  - a flipbook and clip per action;
  - `actions@<name>`;
  - the Board part lists shots with unapproved actions;
  - a panel, a prompt and tests.
- [X] T041 [US6] New film → Remotion on the app (research R12): the form (template or blank, topic, seconds, language), the job starts with `workflow: "full"`, and the agent follows the steps. Tests.
- [ ] T042 Remove `soon` from `workflow.WAVE2`, update the docs, run all suites, and run the coin-flip animatic, camera and actions on the app.

---

## Dependencies

- Phase 2 blocks everything. T002 → T003. T005 → T006 → T007.
- US1 (Phase 3) and US2 (Phase 4) both depend only on Phase 2 and can go in parallel. Inside each: kit/core first, then CLI, then the server and UI, then the worker.
- Phase 5 needs US1 (Design carry) and the T006 gates.
- Phase 7 needs wave 1 merged.

## Parallel examples

- T004, T008 while T005/T006 are written.
- T009 (kit TSX) alongside T011 (Python design module).
- T021 (fixer) alongside T022 (partvideo).
- T018/T019, T028/T029 and T033 as soon as their code exists.

## Implementation strategy

MVP = Phase 2 + US1 (Design in the same film). Then US2 parts, then the coin-flip move. One PR for wave 1, a second for wave 2.
