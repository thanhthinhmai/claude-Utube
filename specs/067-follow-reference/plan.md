# Implementation Plan: Follow a reference video, as studio commands

**Branch**: `067-follow-reference` (work continues on the current working branch; commits only of named files, when the owner asks) | **Date**: 2026-12-15 | **Spec**: [spec.md](spec.md)

## Summary

Turn the hand workflow of ifn-follow into studio commands:
- `learn captions` / `learn lines` (style-learn) — YouTube captions through the yt-dlp the studio already uses, markers kept, sentences aligned on Whisper words, sentences and markers per reference shot.
- `remotion follow` — the film's camera generated from `learn camera` measurements into `episode/follow.tsx`, using a new kit module `kit/follow.tsx` (`easeRef`, `FollowMove`: log zoom, measured quarters, pull start `1/(1−p)`, drift sign from the picture).
- `remotion compare|strip|sbs` — the checks against the reference (move/zoom/ease/drift numbers, stills beside reference frames, side-by-side video).
- `shot-words.json` written by `wi plan`; `keys` in `episode.json`; plan rule `rm_key_word`.
- `remotion sound-suggest` — per film shot, the reference setting's learned sounds, density, quiet places, markers, library match.
- `film push|pull` — copy to/from the app store the owner uses (local data dir or the `ClaudeUtube` WSL distribution), guarded by a sync record; `film replace` unchanged.
- Skill and guide sections.

## Technical Context

**Language/Version**: Python 3.12 (`tools/.venv` for style-learn; system `python3` for filmcheck/remotion CLI), TypeScript/React (Remotion 4.0.530 kit), POSIX sh (`bin/studio`).
**Primary Dependencies**: yt-dlp (already in `deps learn --extra`), numpy, OpenCV (`camtrack` already), ffmpeg, Pillow (labels in sbs; already in venv), Remotion renderer via `tools/remotion/engine.py`.
**Storage**: JSON files: `references/<set>/profile/<v>/captions.json`, `lines.json`; `films/<f>/episode/episode.json` (`follow`, `keys`), `episode/follow.tsx` (generated), `episode/shot-words.json`, `out/compare.json`, `out/sound-suggest.json`; app store `<data>/accounts/<owner>/films/<f>/.sync.json`.
**Testing**: `sh tests/learn/run.sh` (captions/lines with recorded VTT), `sh tests/remotion/run.sh` (follow, compare math, keys rule, sound suggest, push/pull with a fake store and a fake `wsl.exe`), `sh tests/filmcheck/run.sh` (plan rule), `tests/online/test_guide.py` (guide commands).
**Target Platform**: Linux / WSL2 (the owner's machine); push/pull's distro path only on WSL.
**Performance Goals**: captions + lines for an 18-min reference < 1 min after download; `remotion follow` < 5 s; `compare` re-measures only the film's shots (camtrack per shot, ~1 s each).
**Constraints**: no network/GPU in tests; never send Sonniss audio to models (sound-suggest reads names only); old films unchanged (no `follow`/`keys` → nothing new runs); the kit change is additive.
**Scale/Scope**: references of 10–30 min, 200–400 shots; films of 10–60 shots.

## Constitution Check

| Principle | Status |
|---|---|
| I Spec first, no tech in spec | ✓ spec has no tech; tech here |
| II No guessing | ✓ defaults in spec Assumptions; overrides need a written reason (FR-008) |
| III MVP by story | ✓ US1, US2, US3 are P1 and each testable alone |
| IV Measured | ✓ SC-001..007 numeric; tests per story; real run on ifnation-reborn/ifn-follow |
| V Simple | ✓ plain modules next to their families; one new kit file; no new service |
| VI Library untouched | ✓ nothing in `lib/` |
| VII Engines | ✓ Remotion only; all pictures by studio code |
| VIII Learn by measuring | ✓ camera from measurements, lines from captions, sound from learned events, verdicts with numbers |
| IX Spec-kit for software | ✓ tools only; no per-film spec |
| Copyright | ✓ captions and lines stay in `references/` (not in git, not in films); a follow film copies **camera and acting style** per shot, its story/narration must be our own (the ifn-follow test narrates the reference's story: internal test, never published) — the skill section says so |

Re-check after design: no change.

## Project Structure

### Documentation (this feature)

```text
specs/067-follow-reference/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/cli.md
└── tasks.md
```

### Source Code

```text
tools/style-learn/sl/captions.py      # US1: fetch (yt-dlp subtitles), parse VTT, markers, align on words.json
tools/style-learn/sl/lines.py         # US1: sentences + markers per reference shot
tools/style-learn/learn.py            # + subcommands captions, lines
tools/remotion/kit/follow.tsx         # US2: easeRef, FollowMove (kit, additive; exported in kit/index.ts)
tools/remotion/follow.py              # US2: episode.json follow → episode/follow.tsx (+ check of overrides)
tools/remotion/compare.py             # US2: re-measure film shots (camtrack), compare to reference, out/compare.json
tools/remotion/strip.py               # US2: film frames beside reference frames (CPU stills)
tools/remotion/sbs.py                 # US2: side-by-side video with labels
tools/remotion/keys.py                # US4: shot-words.json; key-action check (shared with filmcheck)
tools/remotion/wi/plan.mjs|py hook    # US4: wi plan writes shot-words.json (call keys.write after plan)
tools/filmcheck/plancheck.py          # US4: rule rm_key_word for Remotion films
tools/remotion/soundsuggest.py        # US5
tools/filmcheck/appsync.py            # US3: find store (local / WSL distro), sync record, push, pull
tools/filmcheck/cli.py                # + film push|pull
tools/remotion/cli.py                 # + follow, compare, strip, sbs, sound-suggest, words
.claude/skills/film-make/SKILL.md, docs/guide/06-video-remotion.md, tools/remotion/CLAUDE.md, tools/CLAUDE.md, CLAUDE.md
tests/learn/test_captions.py, test_lines.py
tests/remotion/test_follow.py, test_compare.py, test_keys.py, test_soundsuggest.py, test_appsync.py
```

**Structure Decision**: each part lives with the tools it extends (style-learn for reference learning, remotion for film-side steps, filmcheck for the app store and plan rules), following specs 039/044/050.

## Complexity Tracking

| Item | Why needed | Simpler alternative rejected because |
|---|---|---|
| Fake `wsl.exe` in tests | push/pull must reach the distro store; tests have no Windows | testing only the local store would leave the 2026-12-14 path (the distro) untested |
| Sync record with checksums | detect app-side changes since the last sync | mtimes alone: tar copies keep mtimes and the app job copies files, so times lie |
