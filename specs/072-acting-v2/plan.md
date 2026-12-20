# Implementation Plan: Acting v2 for the Remotion characters

**Branch**: `072-acting-v2` | **Date**: 2026-12-17 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/072-acting-v2/spec.md`

## Summary
Add an **acting layer** to the shared Remotion character (`tools/remotion/kit`). It is on only for films that wrap their episode with `withActing(…)`; without that wrapper the rig takes the old code path, so the frames are the same as before.

- **Face** (inside `Hero`, from the frame and a React context):
  - mouth openings driven by the words, on three levels;
  - seeded blinks and eye darts;
  - brows that lift on emphasis words;
  - expression changes blended over 3 frames.
- **Body**:
  - small breath, head bob and nod inside `Hero`, kept small enough that held props stay within 2 px of the hand;
  - a helper `liven(pose, …)` for weight shift and the action accent (wind-up, overshoot, settle) around keyed frames. Film helpers that also place props (`Who`/`poseOf`) call it, so props follow.

The data come from the existing `words.json`, `timeline.json` and `episode.json` (`keys`, plus new optional `speak` and `keys[].who`). Looks are given character names via `nameLook`.

The new command `remotion acting` reviews the motion:
- a side-by-side video over a shot range;
- flipbooks around each key;
- face, mouth and pose changes per second for ours and the reference, counted by the same independent Opus labeler on frame sheets;
- a `--probe` that checks the pure acting functions against the words and keys.

`remotion acting-learn` measures the reference (ifnation-reborn) the same way, and the defaults are tuned to it.

The proof is coin-flip part 1: `withActing` on, then `remotion fix coin-flip S1…S60` on the GPU (same cuts and audio). Part 1 is cut from the result and three clips go to the owner. Master 2 is kept aside until the owner decides.

## Technical Context
- **Language/Version**:
  - TypeScript / React 18 on Remotion 4.0.530 (kit);
  - Python 3.12 (tools, `tools/.venv`);
  - Node through esbuild, for pure-function tests.
- **Primary Dependencies**:
  - Remotion (`useCurrentFrame`), the existing kit (`rig.tsx`, `episode.tsx`, `walk.tsx`);
  - ffmpeg and Pillow (sheets, sbs, flipbooks);
  - the studio's `claude -p` labeler pattern (`tools/filmcheck/labeler.py`, model from `config model`, Opus).
- **Storage**: files only.
  - Per film: `episode/episode.json` (`speak`, `keys[].who`) and `out/acting/` (sbs.mp4, flip-*.jpg, sheets, rates.json, report.md).
  - Reference: `references/<set>/profile/acting.json`.
- **Testing**:
  - `tests/remotion/test_acting.py`: pure functions in Node; the old path stays pixel-identical; CLI on a fake film;
  - all suites: `sh tests/run.sh`, `tests/render`, `tests/learn`, `tests/ui`, `tests/filmcheck`, `tests/remotion`.
- **Target Platform**: WSL2 Ubuntu. GPU render through headful Chrome on WSLg.
- **Project Type**: shared render kit plus CLI tools.
- **Performance Goals**: acting adds ≤ 30 % render time per frame (SC-006). The probe takes < 10 s for 60 shots.
- **Constraints**:
  - deterministic: no `Math.random`, seeds from names or tree position;
  - without `withActing`, the code path is unchanged (SC-005);
  - GPU only and no timeout wrappers;
  - no ElevenLabs credits.
- **Scale/Scope**:
  - one kit module and small changes in `rig.tsx` and `episode.tsx`;
  - two CLI commands;
  - coin-flip part 1 (60 shots, 3,560 frames).

## Constitution Check
| Principle | Status |
|---|---|
| I Spec first | spec.md written; no tech in spec ✓ |
| II No guessing | "Who speaks during narration" is decided by measuring the reference (R2), not assumed ✓ |
| III MVP by story | US1 and US2 (kit layer) and US4 (part 1) form the MVP; US3 (review) is P2 but its probe and sheets are needed for SC-001–004, so the parts it needs are built inside the MVP ✓ |
| IV Measurable | SC-001–006 counted by the probe, the labeler and frame comparison; the owner watches the clips ✓ |
| V Simple | One module (`acting.tsx`) and one context; no new engine. Complexity noted below |
| VI Library untouched | `lib/` not touched ✓ |
| VII Engines | Remotion only; no AI images; the labeler only reads frames we drew and reference frames ✓ |
| VIII Learn by measuring | Reference rates are measured (`acting-learn`) and stored as evidence ✓ |
| IX Spec-kit for software | The kit and tools go through spec-kit; coin-flip changes are film data (index.tsx wrapper, cast names, speak and who marks) ✓ |

Owner constraints:
- Opus for every Claude call;
- no commit of the owner's own edits;
- whatif-classic is not touched;
- branch 071 is not touched.

## Project Structure

### Documentation (this feature)
```text
specs/072-acting-v2/
├── plan.md  research.md  data-model.md  quickstart.md
├── contracts/acting-api.md   # kit API (withActing, nameLook, liven, Pose.who, Face drawing)
├── contracts/cli.md          # remotion acting / acting-learn
└── tasks.md                  # next step
```

### Source Code (repository root)
```text
tools/remotion/kit/
├── acting.tsx        # NEW: pure functions (mouthAt, blinkAt, dartAt, browAt, emphasis, breath, accentAt, liven),
│                     #      ActingContext, withActing(), nameLook()
├── rig.tsx           # Hero: reads ActingContext when present → face layer + small body layer; Face: mouth open
│                     #       levels, brow lift, blended expression; Pose.who?
├── episode.tsx       # Episode/Board pass the shot id + shot start into the context when withActing wraps
└── index.ts          # export acting
tools/remotion/
├── acting.py         # NEW: review (sbs over range, flipbooks, sheets, labeler calls, rates table, probe)
├── actlearn.py       # NEW: reference measurement → references/<set>/profile/acting.json
├── sbs.py            # + optional shot range
└── cli.py            # + acting, acting-learn
tests/remotion/test_acting.py   # NEW
.claude/skills/film-make/SKILL.md, tools/remotion/CLAUDE.md, docs/guide (Remotion video page)   # workflow step
films/coin-flip/ (not in git): episode/index.tsx (withActing), coin_cast.tsx (nameLook), set_beach.tsx (liven in
                                Who/poseOf), episode.json (speak, keys[].who for S1–S60)
```

**Structure Decision**: one new kit module and two new tool modules, following the existing patterns of `withCam`, `follow` and `sbs` and `strip`.

## Complexity Tracking
| Addition | Why needed | Simpler alternative rejected because |
|---|---|---|
| React context + `withActing` wrapper | `Hero` only gets a pose; the mouth needs the frame, the words and who speaks | Passing words into every shot means rewriting 315 shots, which goes against the spec ("without rewriting shots") |
| Body life split (Hero: head, breath; `liven`: weight shift, accent) | Props are placed outside `Hero` from the pose; moving the torso inside `Hero` would leave props behind | Doing all body motion in `Hero` makes props drift; doing all of it in film helpers misses the 53 direct `<P>` calls |
| Labeler counting for rates | The reference is only pixels, so the same counter has to read both films (FR-012) | Exact rig counts work only for ours and would not be like-for-like |
