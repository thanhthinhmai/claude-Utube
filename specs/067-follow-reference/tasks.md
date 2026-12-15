# Tasks: Follow a reference video, as studio commands (067)

**Input**: spec.md, plan.md, research.md, data-model.md, contracts/cli.md, quickstart.md
**Tests**: requested by the spec (FR-023, SC-007): each story has tests that run without network/GPU.

## Phase 1: Setup

- [X] T001 Add test fixtures: a recorded manual VTT and an auto (rolling) VTT with markers, a small words.json and shots.json in `tests/learn/data/captions/`
- [X] T002 [P] Add a fake `wsl.exe` script and fake app store builder helper in `tests/remotion/appstore.py`

## Phase 2: Foundational

- [X] T003 Shared reference readers (shots of a video, camera measurement per shot, words, sets) in `tools/remotion/refdata.py` (reads `references/<set>/profile/...`, no writes)

## Phase 3: US1 lines and markers (P1)

- [X] T004 [P] [US1] Tests for VTT parsing (manual, rolling auto merge, markers inside sentences, repeated lines) and alignment on words (aligned / unaligned) in `tests/learn/test_captions.py`
- [X] T005 [P] [US1] Tests for lines per shot (largest share, `also` ≥ 0.3 s, markers by time, words-only fallback) in `tests/learn/test_lines.py`
- [X] T006 [US1] `tools/style-learn/sl/captions.py`: fetch with yt-dlp (`skip_download`, manual before auto, language from words/`--lang`), `--vtt FILE` for offline, parse VTT, merge rolling cues, extract markers, align sentences on `words.json`, write `profile/<v>/captions.json`
- [X] T007 [US1] `tools/style-learn/sl/lines.py`: sentences (captions or words-only split at punctuation/pauses ≥ 0.6 s) and markers per shot → `profile/<v>/lines.json`
- [X] T008 [US1] Subcommands `captions`, `lines` in `tools/style-learn/learn.py` (exit codes per contracts/cli.md)
- [X] T009 [US1] Real run on ifnation-reborn: `learn captions` + `learn lines`; SC-001 against `profile/rep-lines.json`; record the result in this file

## Phase 4: US2 camera from the reference and checks (P1)

- [X] T010 [P] [US2] Tests: generator math (push/pull start, drift sign, ease passthrough, override needs why, unreliable refused, own shot skipped) and generated TSX compiles, in `tests/remotion/test_follow.py`
- [X] T011 [P] [US2] Tests: compare verdicts on synthetic measurements (move, zoom ±1, ease ±0.10, drift sign) in `tests/remotion/test_compare.py`
- [X] T012 [US2] Kit module `tools/remotion/kit/follow.tsx` (`easeRef`, `FollowMove`, `Mv` type) exported from `tools/remotion/kit/index.ts`; additive only
- [X] T013 [US2] `tools/remotion/follow.py`: read `episode.json → follow`, reference measurements via refdata, overrides with why, write `episode/follow.tsx` (`FOLLOW`, `followShot`)
- [X] T014 [US2] `tools/remotion/compare.py`: cut film shot clips from the master/raw by timeline, `camtrack.measure`, compare, print table, `out/compare.json`
- [X] T015 [US2] `tools/remotion/strip.py` (CPU stills via `engine`, reference frames by ffmpeg, film above reference) and `tools/remotion/sbs.py` (reference clips concat | film, label bar)
- [X] T016 [US2] Subcommands `follow`, `compare`, `strip`, `sbs` in `tools/remotion/cli.py`
- [X] T017 [US2] Real check on ifn-follow: add the `follow` block (ids from `profile/rep.json`, sea override with why), `remotion follow` (no write) vs current `follow.tsx` numbers (SC-002); `remotion compare` vs `profile/follow-compare.json` (SC-003); strip + sbs files written

## Phase 5: US3 safe push/pull to the app (P1)

- [X] T018 [P] [US3] Tests in `tests/remotion/test_appsync.py`: first push with differing app episode refused (replay of 2026-12-14, SC-004, no app file changed); pull brings files and keeps project backups; push after pull keeps prev, copies, md5 ok; notes newer than record refused; store via fake `wsl.exe`
- [X] T019 [US3] `tools/filmcheck/appsync.py`: store discovery (`--dir`, local app, WSL distro via `wsl.exe -l -q`), file listing + md5 both sides, sync record, push, pull
- [X] T020 [US3] `film push|pull` in `tools/filmcheck/cli.py`
- [X] T021 [US3] Real: `film pull ifn-follow` then `film push ifn-follow` on the owner's store reports in sync / no-op (video identical) and writes the record

## Phase 6: US4 actions on the words (P2)

- [X] T022 [P] [US4] Tests in `tests/remotion/test_keys.py`: shot-words frames, occurrences, rule pass at 0–4, error outside with frame to move to, missing word, no keys → nothing
- [X] T023 [US4] `tools/remotion/keys.py` (`shot_words`, `write`, `check`) and `remotion words` subcommand; `wi plan` writes `shot-words.json` after the timeline
- [X] T024 [US4] Rules `rm_key_word`, `rm_key_word_missing` in `tools/filmcheck/plancheck.py` for Remotion films (+ `tiers` rule names, exemption per shot by the owner)
- [X] T025 [US4] Real: `remotion words ifn-follow`; declare keys for the synced shots from the agents' reports; `qc plan` passes; SC-005 with S4 frame 62

## Phase 7: US5 sound suggestion (P2)

- [X] T026 [P] [US5] Tests in `tests/remotion/test_soundsuggest.py` (setting grouping, sure/likely apart, density, markers, library match by name, to-make total, no audio opened)
- [X] T027 [US5] `tools/remotion/soundsuggest.py` + `remotion sound-suggest` subcommand
- [X] T028 [US5] Real: `remotion sound-suggest ifn-follow`

## Phase 8: US6 docs (P3) and polish

- [X] T029 [US6] Skill section "Theo một video mẫu" in `.claude/skills/film-make/SKILL.md` (8 steps, commands, lessons, copyright note: story/narration our own)
- [X] T030 [P] [US6] Guide `docs/guide/06-video-remotion.md` section; `tools/remotion/CLAUDE.md`, `tools/CLAUDE.md`, `CLAUDE.md` one line each
- [X] T031 Run all suites: `sh tests/run.sh`, `tests/learn`, `tests/filmcheck`, `tests/remotion`, `tests/render`, `tests/online` (guide test)

## Dependencies

- T003 before US2, US5. US1, US2, US3 independent after Phase 2. US4 independent. US5 reads US1 output (markers) but works without it. US6 last.

## Implementation strategy

MVP = US1 + US2 + US3 (all P1). Then US4, US5, US6.

## Results

### US1 (T009, 2026-12-15)
- `sh bin/studio learn captions ifnation-reborn` (network, YouTube): the video has no uploader captions; automatic `en-orig` fetched (`profile/v01/captions.en-orig.vtt`). 325 sentences, all 325 placed on `words.json` (`aligned: true`). Exit 0.
- Markers: 16 found (crying 2, laughter 1, music 10, screaming 1, snorts 2), the same 16 as `transcript.txt` (its 15 bracketed lines hold 16 markers; one line has [music] and [crying]); every one in the same order, same kind, inside its transcript chunk's time span.
- `sh bin/studio learn lines ifnation-reborn`: `profile/v01/lines.json`, 351 shots, 349 with words. Exit 0.
- SC-001: `profile/rep.json` holds 24 settings (not 23). 24/24 = 100 % of their reference shots share at least one sentence (normalised: lowercase, no punctuation, no markers, no `>>`) with `rep-lines.json` `said`, counting `said` + `also`; 21/24 on `said` alone (fair S114, toy_store S066, principal S081 hold the shared sentence as `also`, a sentence spanning the cut). Passes (≥ 90 %).
- Tests: `tests/learn/test_captions.py` (13), `tests/learn/test_lines.py` (7), offline on fixtures in `tests/learn/data/captions/`.

### US2 (T017, 2026-12-15)
- `films/ifn-follow/episode/episode.json` got a `follow` block (23 shots, ids from `profile/rep.json` by each shot's `desc`; S13 sea override `px -1177.3, py -82.4` with its why). Backup of the file before: scratchpad `ifn-follow-episode.json.bak`. `episode/follow.tsx` not touched.
- SC-002: `remotion follow ifn-follow --out <scratch>` vs the hand `follow.tsx`: same move 23/23, max zoom difference 0.0000 points, max ease difference 0.0000 per quarter, max drift difference 0.00 px (identical numbers).
- SC-003: `remotion compare ifn-follow` on the delivered `ifn-follow-final.mp4` (14 s, CPU): move 23/23, |zoom| off median 0.51 points; out of tolerance S3, S11, S13, S15, S16, S18, S19, S22. The hand `compare.py` run on the same video (copy writing to the scratchpad, `profile/follow-compare.json` untouched) gives the identical 23/23 measurements and, with the same tolerances, the identical out list. The stored `profile/follow-compare.json` (16:24 on 12-14, before the S8/S15/S20/S21/S22 fixes) would give S3, S8, S11, S13, S16, S18, S19, S20, S21: the difference is the film, not the tool.
- `remotion strip ifn-follow --shots S4,S13 --n 5` → `out/strips/S4.jpg`, `S13.jpg` (CPU stills, 17 s); `remotion sbs ifn-follow` → `out/ifn-follow-sbs.mp4` (1920×680, 1947 frames = the film, 29 s).

### US4 (T025, 2026-12-15)
- `remotion words ifn-follow` → `episode/shot-words.json` + `.md` (S4: hand@8, stack@25, Quit@43, same as `SHOT-WORDS.md`).
- Keys declared from the set files' constants: S1 hundred 7, stops 30, truck 61; S4 hand 9 (stack up), stack 26 (take), Quit 43 (kick). `qc plan ifn-follow`: no `rm_key_word*` issue (the plan still fails on its 5 older issues: shot_long S7/S13/S20/S23, pace_open).
- SC-005: S4 hand set to frame 62 → `✗ S4 9.80 s rm_key_word 62 outside 8–12 … → move the key pose to frame 10`; back to 9 → passes.

### US5 (T028, 2026-12-15)
- `remotion sound-suggest ifn-follow` → `out/sound-suggest.json`, 23 shots, settings from `profile/sets.json`, markers from `lines.json`; to make 22 kinds (5 sure: aquarium bubbles, cartoon boing, fire crackling, sneakers squeaking, zipper); e.g. S1 street 5.4 sure/min, markers crying + music, coins dropping → coin, dog barking → dog_bark.

### Tests (2026-12-15)
- New: `tests/remotion/test_follow.py` (7), `test_compare.py` (9), `test_keys.py` (9, includes the plan rule and owner-only exemption), `test_soundsuggest.py` (3). `sh tests/remotion/run.sh` 170 OK; `sh tests/filmcheck/run.sh` 609 OK (3 skipped).

### US3 real run (T021, 2026-12-15)
- First real `film pull ifn-follow` failed: `wsl.exe -- sh -c …` joins the words for the login shell, so `"$1"` was empty and the store resolved to `films/` itself. Fixed: `wsl.exe --exec`, and the found path must end in `/films/<film>`; the fake `wsl.exe` now accepts only `--exec`.
- Second pull took the app's `episode/episode.json` over the project's newer one (the project had just gained `follow`/`keys`; no record yet, so no way to tell which side was newer). Restored from `.pulled/`. Fixed: with a record, a file changed on both sides is refused (`--force` to take the app's, yours kept in `.pulled/`); every overwritten file is printed with ⚠. Tests: `test_pull_refuses_file_changed_on_both_sides`, `test_project_only_change_is_not_pulled_over`.
- Then `film push ifn-follow`: 3 code files, md5 checked, video identical (not copied); app `ifn-follow.mp4` d8bb32c0… and `.prev.mp4` 470ad114… unchanged; next `film pull`: already in sync. SC-004 ✓ (fake replay test + real run).

### Lead fixes after the agents
- `kit/follow.tsx` was exported from `kit/index.ts`: that changes every film's kit hash (full re-render of all Remotion films). Now imported as `'../../engine/follow'` and counted only for films importing it (`film.uses_follow`), like `kit/cam`. Generated `follow.tsx` type-checks (scratch copy of ifn-follow).
- `follow` and `keys` of `episode.json` are left out of `reuse_key` (data, not drawn).
- T031: remotion 172 OK · filmcheck OK · learn OK · render OK · online 277 OK (guide test) · tests/run.sh 87/87.
