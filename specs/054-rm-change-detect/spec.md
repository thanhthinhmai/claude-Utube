# Feature Specification: Remotion films see every code change, and only picture changes

**Feature Branch**: `054-rm-change-detect`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "có tối ưu được hơn không? … ok làm đi" — on `thousand-days` (4 h 20 min) about 40 min went to change detection that was too blunt in one direction and blind in the other:
- Edits to the film's own helper files (`episode/kinds.tsx`, `episode/inserts.tsx`) were not seen: the stale bundle was reused (old pictures in stills and qc), the self-check stayed "passed", `fix` without names and `render` saw no changed shot, so 31 shots had to be listed by hand and the bundle deleted by hand. `render` could even keep a raw video that no longer matches the code.
- Edits that do not touch the picture (HANDOFF.md, the `sound` block of `episode.json`, sound volumes in `timeline.json`) made the Shots point stale (about 6 times: `qc plan` + `qc shots` + approve again) and made `qc shots` measure the whole film again (2–5 min each, about 8 times).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A change in a helper file redraws exactly the shots that use it (Priority: P1)

Claude edits a function in a film's own helper file (any `episode/*.tsx` other than `shots.tsx`, `index.tsx`, `parts.tsx`). Every tool sees it: the bundle is rebuilt, the shots whose code reaches that function become "changed" (self-check stale for them, `qc shots` re-measures them and their neighbours, `render`/`fix` without names draw only them), and the other shots are kept.

**Why this priority**: today such an edit is invisible; it gives wrong stills and qc frames, and costs hand work (bundle delete, shot lists, `--full`).

**Independent Test**: on a fake film with `helpers.tsx` defining `macro` and `wide`, editing `macro` marks exactly the shots that call `macro` as changed (shot hashes, self-check, render plan), and the bundle key changes; editing a line outside any declaration marks the whole film.

**Acceptance Scenarios**:

1. **Given** shots S1, S3 call `macro` (from `helpers.tsx`) and S2 calls `wide`, **When** the body of `macro` changes, **Then** the shot hashes of S1 and S3 change, S2's does not, and the bundle key changes.
2. **Given** `macro` calls a private helper `drawItem` in the same file, **When** `drawItem` changes, **Then** S1 and S3 change (dependencies followed through the file).
3. **Given** a change to an import line or other top-level statement in a helper file, **When** the film is checked, **Then** it counts as a shared change (whole film), like `parts.tsx` today.
4. **Given** only S1 and S3 changed this way, **When** `render` runs, **Then** it draws only S1 and S3 and keeps the rest of the raw video.

---

### User Story 2 - Sound and notes do not make the picture stale (Priority: P1)

Claude adds or changes the film's sound (`episode.json` → `sound`, the sound files and volumes in `timeline.json` → `audio`) or writes notes (HANDOFF.md, other files outside `episode/`, `public/` sound files). The Shots point stays approved, the plan and shot checks stay valid, and `qc shots` keeps the frames cut from the raw video (nothing to measure again), because the picture did not change.

**Why this priority**: each false "stale" cost a full re-check and re-approval (3–6 min) and blocked `render`.

**Independent Test**: on a fake Remotion film with an approved Shots point, writing HANDOFF.md, changing `episode.json` → `sound` and `timeline.json` → `audio` leaves the Shots point approved and `qc shots` reports 0 frames drawn; changing a shot's code or `episode.json` → `script` makes it stale.

**Acceptance Scenarios**:

1. **Given** an approved Shots point, **When** HANDOFF.md is written at the film root, **Then** the point is still approved.
2. **Given** an approved Shots point and a current raw video, **When** `episode.json` → `sound` and `timeline.json` → `audio` change, **Then** the point is still approved, the raw video still counts as current for qc frames, and `qc shots` draws nothing.
3. **Given** an approved Shots point, **When** a shot's code, the shot list, the words, or the script text changes, **Then** the point is stale as today.

### Edge Cases

- A helper file that is added or removed: shared change (whole film).
- A name declared in two helper files, or a name a shot uses that no helper declares: no dependency is invented; only declared names count.
- A shot that uses a helper only through another helper (`wide` → `Actors` → `act`): followed transitively.
- Page and After Effects films: unchanged (this is Remotion only).

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The film's code key (bundle key, build record) MUST include every `.ts`/`.tsx` file under `episode/`.
- **FR-002**: For helper files (every `episode/*.ts(x)` except `shots.tsx`, `index.tsx`, `parts.tsx`), each top-level declaration (`const`, `let`, `function`, `type`, `interface`, `class`, `enum`, with or without `export`) MUST get its own hash; the rest of the file (imports, other statements, the list of declared names) MUST count as shared code (whole film).
- **FR-003**: A shot's hash MUST include the hashes of the helper declarations its code reaches, following names through helper declarations transitively.
- **FR-004**: `render` reuse, `fix` without names, `qc shots` incremental and the self-check signatures MUST use these shot hashes, so a helper edit marks exactly the reaching shots.
- **FR-005**: For a Remotion film, the Shots point and the plan/shot check results MUST depend only on what makes the picture and the plan: `episode/` code, `timeline.json` without `audio`, `episode.json` without `sound`, `words.json`, `chapters.json`, `film.json`; not on notes, `public/` sound files, `selfcheck.json` or other files.
- **FR-006**: The raw video MUST count as current for qc frames when its picture matches (kit, shared code, shot list and lengths, shot hashes, full scale, GPU), whatever the sound.
- **FR-007**: Page and After Effects films MUST keep their current behaviour.

## Success Criteria *(mandatory)*

- **SC-001**: In the fake-film tests, a helper edit marks 100 % of the shots that reach it and 0 % of the others.
- **SC-002**: Writing notes or changing only sound never makes the Shots point stale and draws 0 qc frames.
- **SC-003**: On `thousand-days`, an edit inside `macro` in `inserts.tsx` lists exactly the `macro` shots as changed (self-check and `remotion state`), and `qc shots` after a sound-only change reports 0 shots drawn.
- **SC-004**: All five suites pass.

## Assumptions

- Top-level declarations in helper files start at column 0 (`export const X`, `const X`, `function X`, `type X`); the films' files follow this. A declaration ends where the next top-level declaration or statement starts.
- Name references are found by whole-word match of declared names inside a block (a name in a comment or string also counts: a few extra redraws, never a missed one).
- `parts.tsx` and `index.tsx` stay shared (whole film), as the template defines them.
