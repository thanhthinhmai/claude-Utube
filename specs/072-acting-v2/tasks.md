# Tasks: Acting v2 for the Remotion characters (072)

**Input**: specs/072-acting-v2/ (plan, research, data-model, contracts, quickstart)
**Tests**: requested by the constitution (IV): pure-function tests, old-path identity, CLI on a fake film.

## Phase 1: Setup
- [X] T001 Record the baseline:
  - copy master 2 to `films/coin-flip/out/coin-flip-final.master2.mp4` (a real copy);
  - save `films/coin-flip/episode/{index.tsx,coin_cast.tsx,set_beach.tsx,episode.json}` to `films/coin-flip/plan/before-acting/`.
- [X] T002 [P] Render reference frames of an existing film that has no `withActing` (bright-life template film or ifn-follow: 6 frames across 3 shots) with the current kit, to `/tmp/claude-1000/s/923958274527/scratchpad/old-frames/`, for SC-005.

## Phase 2: Foundational (blocks all stories)
- [X] T003 Create `tools/remotion/kit/acting.tsx` with:
  - `ActingContext` and `ActingData` (`fps`, `shots`, `words` in seconds, `keys`, `speak`, `narration` `'off'|'hero'`, `hero` default `you`);
  - `nameLook` (a WeakMap) and `lookName`;
  - `shotWords(shotId)` → `{w, f0, f1, emph, n}` (shot-relative frames from the word seconds minus the shot start).
- [X] T004 Add `withActing(ep, data)` to `tools/remotion/kit/acting.tsx`. It wraps each shot component so the shot renders inside `<ActingContext.Provider value={{…data, shot: id, first}}>`. Export it from `tools/remotion/kit/index.ts`. Without the wrapper no provider exists.
- [X] T005 Add the optional Pose fields `who?: string`, `still?: boolean` and `walking?: boolean` in `tools/remotion/kit/rig.tsx` (absent = old behaviour). In `tools/remotion/kit/walk.tsx`, `frontWalk` callers may set `walking`.
- [X] T006 Write `tests/remotion/test_acting.py` (esbuild + Node, like `test_frontwalk.py`). Test 1: render `Hero` to static markup for 5 poses with no provider, before and after the change. The SVG must be byte-identical: compare against a snapshot generated from `git show main:tools/remotion/kit/rig.tsx`.

## Phase 3: US1: Faces that talk and think (P1) 🎯 MVP
**Goal**: mouths on words, blinks, darts, brows, blended expression changes.
**Independent test**: `test_acting.py` pure checks plus `remotion acting --probe-only` (SC-002).

- [X] T007 [US1] Write the pure functions in `tools/remotion/kit/acting.tsx`:
  - `mouthAt`: 3 levels, `|sin(π·n·u)|`, held at least 2 frames; closed within 4 frames after a pause of 0.3 s or more;
  - `blinkAt`: seeded intervals of 2–6 s, 3 frames;
  - `dartAt`: every 1.2–3.5 s, ±0.15–0.35, a 2-frame move;
  - `emphasis`: clause end, number, or a word of 7 or more letters, spaced at least 1.2 s;
  - `browAt`: rise in 3 frames, decay in 8;
  - a seed hash.
- [X] T008 [US1] In `Hero` (`tools/remotion/kit/rig.tsx`), when the context exists:
  - resolve the name (`pose.who` → `lookName(look)` → `useId` seed);
  - decide whether the character is speaking now (`speak` marks; narration default per `data.narration` and `hero`);
  - pass `mouth`, `blink` (max with keyed), `look` (+dart, clamped) and `brow` to `Face`;
  - skip the face layer below scale 0.45, except blinks.
- [X] T009 [US1] In `Face` (`tools/remotion/kit/rig.tsx`), add optional props `mouth` (0|0.5|1), `brow` (0..1) and `mix` `{prev, u}`:
  - open mouth per expression family (R3);
  - a thin brow lift for brow-less expressions when brow > 0.15, and the existing brows raised by `brow·6` px;
  - blends draw the old mouth at scale 1→0.4 and the new one at 0.4→1 over 3 frames.
  - With all of these absent, the markup is identical to today.
- [X] T010 [US1] Add `faceAtV2` in `tools/remotion/kit/acting.tsx` (used by `Hero` when the context exists): it returns `{expr, prev, u}`. A key ending in `!` snaps through the old blink.
  - Wire `faceAt` so its output keeps the old shape.
  - Shots keep calling `faceAt`. When the context is on, it also returns `exprPrev` and `exprMix` (it knows the key list and frame). Add the matching optional Pose fields, which `Face` blends. `Hero` alone cannot know the previous key.
- [X] T011 [P] [US1] Extend `tests/remotion/test_acting.py` with checks that:
  - the mouth opens within 2 frames of every word start;
  - the mouth is closed within 4 frames into every pause of 0.3 s or more;
  - blink intervals fall in 2–6 s;
  - darts stay inside ±0.35;
  - the same inputs give the same outputs.

## Phase 4: US2: Bodies that live, actions with weight (P1)
**Goal**: breath, head bob and nod, weight shift, action accent; explicit pose parts win.
**Independent test**: probe SC-003 and SC-004; stills show props still in hand.

- [X] T012 [US2] Add to `tools/remotion/kit/acting.tsx`:
  - `breathAt`: squash 0.006, period 3.2–4.2 s seeded, bob ±1.5 px;
  - `accentAt`: wind-up k−8..k−3 (squash +0.035, tilt −2·dir), hit k..k+2 (squash −0.03), settle as a damped oscillation over 8 frames;
  - `shiftAt`: ±6 rig units over 5–9 s;
  - characters below 0.6 scale (extras) get half amplitude.
- [X] T013 [US2] Add `liven(pose, t, opts)` to `tools/remotion/kit/acting.tsx`. It takes the context explicitly: components use `useActing()`; plain helpers (`poseOf`) read a render-scoped value that the provider sets on each render (one tab renders one frame at a time; see R1). It adds the weight shift (leg compensation as in the film's `shiftW`) unless `still`, `walking` or seated (`legL.b < −45`), and adds the accent for keys whose `who` equals the pose's name. With no context it returns the same object.
- [X] T014 [US2] In `Hero` (`tools/remotion/kit/rig.tsx`), when the context exists and the pose is not `still`:
  - add breath squash and head bob;
  - add a `headTilt` nod of 4° over 4 frames on the speaker's emphasis words;
  - `asleep` (expr `tired` with blink 1) gets breath only at a slower rate.
- [X] T015 [P] [US2] Extend `tests/remotion/test_acting.py` with checks that:
  - `liven` without context returns the same object;
  - a seated or `still` pose gets no weight shift;
  - the accent has a wind-up of at least 3 frames, an overshoot and a settle within 4–10 frames, with the peak unmoved;
  - no 1 s window is free of change for a standing named character.

## Phase 5: US3: Review in motion next to the reference (P2; the probe and sheets are needed by US4)
**Goal**: `remotion acting` and `remotion acting-learn` (contracts/cli.md).
**Independent test**: run on part 1 → `out/acting/{sbs.mp4,flip-*.jpg,sheets/,rates.json,report.md,probe.json}`.

- [X] T016 [US3] Add an optional shot range (`--shots S1-S60|S3,S7`) to `tools/remotion/sbs.py`, and pass it through in `tools/remotion/cli.py`.
- [X] T017 [US3] In `tools/remotion/acting.py`, write `probe(film, shots)`. It bundles `acting.tsx` with esbuild, runs it in Node over the shot words, `speak` and keys, and writes `probe.json`:
  - SC-002 counts: mouth open within 2 frames per spoken word, 0 open frames outside the speaker's words;
  - SC-003: still windows longer than 1 s per named character;
  - SC-004: the accent shape per key with a `who`.
  - Exit codes: 1 = a failure, 2 = an unknown `who` or a film without `withActing`.
- [X] T018 [US3] In `tools/remotion/acting.py`, write `sheets()` and `flipbooks()`:
  - sheets: 24 frames at 12 fps from the 2 s around the middle of each shot (ours from the video; the reference shot from `follow.shots`), 480 px tiles;
  - flipbooks: frames k−10…k+12 every 2 frames per key;
  - both with ffmpeg and Pillow.
- [X] T019 [US3] In `tools/remotion/acting.py`, write `label()`, an independent `claude -p` labeler following the pattern of `tools/filmcheck/labeler.py`: Read only, the model from `config model` (Opus), batches of 6 sheets. Per visible character it returns the changes of mouth, eyes and brows, head, and body and arms, plus whether a mouth moves while words are heard, as JSON. It writes `rates.json` and `report.md` (per second; flag below 0.5× the reference). Exit 3 when the labeler is unavailable; the rest is still written.
- [X] T020 [US3] Write `tools/remotion/actlearn.py` and the `remotion acting-learn <set> [--videos] [--n 60]` command. It writes `references/<set>/profile/acting.json` with:
  - `rates` median, p25 and p75;
  - `by_kind`;
  - `narration_mouth_share`;
  - `narration_default` = `'hero'` if the share is at least 0.30, else `'off'`.
- [X] T021 [US3] Add `cmd_acting` and `cmd_acting_learn` to `tools/remotion/cli.py`, with the flags `--shots`, `--video`, `--no-label` and `--probe-only` and the exit codes of contracts/cli.md.
- [ ] T022 [P] [US3] Add a test of `acting` on a fake film to `tests/remotion/test_acting.py` (rmfake): probe pass and fail, exit 2 on an unknown `who`, and sheets and flipbooks written with `--no-label`.
- [X] T023a [US3] In `tools/remotion/template/` (`remotion new`), wrap `episode/index.tsx` with `withActing` so new films have acting on (FR-008). Extend `tests/remotion/test_acting.py`: a new film has the wrapper and an old fake film does not.
- [X] T023 [US3] Document the workflow step "motion review after the draft, before master":
  - `.claude/skills/film-make/SKILL.md` (Phim Remotion and What If sections);
  - `tools/remotion/CLAUDE.md`;
  - `docs/guide/` (the Remotion video page).

## Phase 6: US4: Prove on coin-flip part 1 (P1)
**Goal**: before, after and side-by-side clips of 0–118.67 s for the owner.
**Independent test**: the clips play; the cut frames equal master 2; the probe passes; rates ≥ 0.7× the reference.

- [ ] T024 [US4] Run `sh bin/studio remotion acting-learn ifnation-reborn --n 60` → `references/ifnation-reborn/profile/acting.json` (sets `narration_default`).
- [X] T025 [US4] Edit the coin-flip film data:
  - `films/coin-flip/episode/coin_cast.tsx`: `nameLook` on YOU, MOM_ and JUNE, plus the other named looks of C01–C02;
  - `films/coin-flip/episode/index.tsx`: `withActing(ep, {words, keys, speak})`;
  - `films/coin-flip/episode/set_beach.tsx`: `Who` and `poseOf` call `liven`, and `stepOf` sets `walking`.
- [X] T026 [US4] Add `speak` marks (Say bubbles and quoted lines) and `keys[].who` for S1–S60 in `films/coin-flip/episode/episode.json`. Use the shot code and `shot-words.md`.
- [X] T027 [US4] Run `sh bin/studio remotion acting coin-flip --shots S1-S60 --probe-only` and fix until exit 0.
- [X] T028 [US4] Run `sh bin/studio remotion build coin-flip --shots S1,S5,S12,S20,S30,S45,S60`. Look at the stills: props in hand, faces read, no clipping. If the self-check is stale, re-pass S1–S60 (the 11 points, `scpass.py`).
- [ ] T029 [US4] Render on the GPU:
  - check that `pgrep -af "cli.py render"` is empty;
  - launch `setsid nohup sh bin/studio remotion fix coin-flip S1,…,S60` with no timeout;
  - exit 3 means a software fallback: stop and ask.
  Log to `films/coin-flip/out/fix-acting.log`.
- [ ] T030 [US4] Cut 0–118.67 s to `films/coin-flip/out/review/coin-flip-p1-v2.mp4` and check that the cut frames and audio match master 2 (SC-006). Note the render time against the same frames before.
- [ ] T031 [US4] Run `sh bin/studio remotion acting coin-flip --shots S1-S60` → sbs, flipbooks and `rates.json`. Watch the sbs and flipbooks (motion, not stills) and fix the flagged shots (another `fix`) at most once.
- [ ] T032 [US4] Send `out/review/coin-flip-p1.mp4` (before), `coin-flip-p1-v2.mp4` and `out/acting/sbs.mp4` with a short report (SC-001–006 numbers), then wait for the owner (SC-008). Nothing else in coin-flip changes, nothing goes to the app, and nothing is committed.

## Phase 7: Polish
- [ ] T033 Old film unchanged: re-render the T002 frames with the new kit and compare them pixel for pixel (SC-005).
- [ ] T034 Run all suites: `sh tests/run.sh`, `sh tests/render/run.sh`, `sh tests/learn/run.sh`, `sh tests/ui/run.sh`, `sh tests/filmcheck/run.sh`, `sh tests/remotion/run.sh` (SC-007).
- [ ] T035 Update `films/coin-flip/plan/HANDOFF.md` and memory with the acting-v2 state. Do not commit until the owner asks; any commit names its files explicitly.

## Dependencies
- Setup → Foundational (T003–T006) → US1 (T007–T011) and US2 (T012–T015) in parallel files only partly (both touch `rig.tsx` and `acting.tsx`, so run them in sequence) → US3 (T016–T023) → US4 (T024–T032) → Polish.
- T024 (reference measurement) only needs US3 T018–T020, so it can run while US1 and US2 are built.

## Parallel examples
- T002 alongside T003–T005.
- T011 and T015 (tests) alongside the US3 tool work in Python files.
- T024 (labeling the reference, Opus calls) alongside T025–T028.

## Implementation strategy
- MVP = US1 + US2 in the kit, the probe and sheets of US3, and US4 on part 1. That is exactly the owner's "test thử với p1".
- The workflow docs (T023) and the polish follow.
- Whole-film application is a later step after the owner approves.
