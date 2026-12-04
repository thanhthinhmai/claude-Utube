# Tasks: Remotion films see every code change, and only picture changes

**Input**: [spec.md](spec.md), [plan.md](plan.md)

## Phase 1: User Story 1 - A helper change redraws exactly the shots that use it (P1)

- [X] T001 [US1] Tests in tests/remotion/test_change_detect.py: helper `macro` edit changes S1/S3 hashes only; private `drawItem` followed; import-line edit changes reuse_key (shared); film_hash changes on helper edit; render plan draws only S1/S3 (fake renderer)
- [X] T002 [US1] Implement code_files, helpers, shot_hashes closure, reuse_key shared, audio_cacheable in tools/remotion/film.py
- [X] T003 [US1] Add helper shared text to selfcheck common() in tools/remotion/selfcheck.py; test self-check stale only for S1/S3

## Phase 2: User Story 2 - Sound and notes do not make the picture stale (P1)

- [X] T004 [US2] Tests in tests/remotion/test_change_detect.py: HANDOFF.md, episode.json sound, timeline.json audio keep tiers.fingerprint and the Shots point; script text / shot code change it; _raw_current stays true after a sound-only change
- [X] T005 [US2] Remotion fingerprint in tools/filmcheck/tiers.py (picture and plan inputs only)
- [X] T006 [US2] Picture-based _raw_current in tools/remotion/cli.py

## Phase 3: Polish

- [X] T007 Document in tools/remotion/CLAUDE.md
- [X] T008 Run the five suites (SC-004)
- [X] T009 Real check on films/thousand-days (SC-003): `remotion state` before/after a no-op edit inside `macro` (reverted), and fingerprint unchanged by HANDOFF.md
