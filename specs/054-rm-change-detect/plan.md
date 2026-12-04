# Implementation Plan: Remotion films see every code change, and only picture changes

**Branch**: `054-rm-change-detect` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary

Make the Remotion film keys follow the code the picture really comes from. `film.py` reads every `episode/*.ts(x)`; helper files are split into top-level declarations with their own hashes, and each shot's hash adds the declarations its code reaches (transitively). The shared key gets the helper files' non-declaration text and declared names. For the review point and the plan/shot check results, a Remotion film's fingerprint covers only the picture and plan inputs (code, timeline without `audio`, episode without `sound`, words, chapters, film.json). The raw video counts as current for qc frames when its picture keys match, whatever the sound.

## Technical Context

**Language/Version**: Python 3.12
**Primary Dependencies**: none new
**Testing**: unittest, `tests/remotion/test_change_detect.py` with the fake film of `rmfake.py` (no Chrome)
**Project Type**: studio CLI tool
**Constraints**: page and AE films unchanged; kit, wi and lib untouched
**Scale/Scope**: 4 source files, 1 test file

## Constitution Check

- I/IX spec-kit for studio software: yes. II: the waste is measured on `thousand-days` (spec Input). IV: SC-001..004 by tests and a real check. V: one parser (~40 lines) in `film.py`, used by the existing keys. VI/VII: lib, kit, wi untouched; Remotion only.

Gate: pass.

## Design

- `tools/remotion/film.py`
  - `code_files(doc)`: every `.ts`/`.tsx` in `episode/`. `hashes()["film_hash"]` = code files + `timeline.json` + `episode.json`.
  - `helpers(doc)` → `{"decls": {name: hash}, "deps": {name: set(names)}, "shared": str}`: for each helper file (code files minus `shots.tsx`, `index.tsx`, `parts.tsx`), split at column-0 lines starting with a letter; a segment matching `^(export )?(default )?(declare )?(const|let|var|function|type|interface|class|enum|async function) NAME` is a declaration, others go to `shared`; `shared` also gets the file names and the sorted declared names.
  - `shot_hashes()`: hash of the shot block + the sorted hashes of the declarations it reaches (whole-word name match, closure over `deps`).
  - `reuse_key()`: adds `helpers()["shared"]`.
  - `audio_cacheable()`: scans every code file.
- `tools/remotion/selfcheck.py` `common()`: adds `F.helpers(doc)["shared"]`.
- `tools/remotion/cli.py` `_raw_current()`: raw file, kind render/fix, scale 1, same `kit_hash`, `reuse_key`, `segments_key` and `shot_hashes`.
- `tools/filmcheck/tiers.py` `fingerprint(d, "all")`: for a Remotion film, entries = code files, `words.json`, `chapters.json`, `film.json` as bytes, plus `timeline.json` without `audio` and `episode.json` without `sound` (stable JSON).
