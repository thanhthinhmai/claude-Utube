# Feature Specification: Remotion templates carry the film's helper files and sound kit, not its per-shot sounds

**Feature Branch**: `055-template-helpers`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: the Remotion template (specs/052) should carry the film's helper files and sound kit, but not the sounds tied to shots. Today `template save` copies only `index.tsx`, `parts.tsx` and the `episode.json` settings. The film's helper files do not travel:
- `kinds.tsx` holds the `Move` camera and the wide/cu/med shot kinds.
- `inserts.tsx` holds macro, sch, ots and low.

So each new film copies them by hand from an old film. `thousand-days` shook and zoomed because it copied the old `Move` of bunker-dark. Also, `episode.json` → `sound` is copied whole, including `events` tied to the film's shot ids (215 at `thousand-days`). That breaks the rule "no audio of the film".

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A new film opens with the template's helpers and sound kit (Priority: P1)

Claude saves a finished Remotion film as a template, then opens a new film from it.
- The new film has the template's helper files, so it gets the same camera, shot kinds and inserts without copying from an old film.
- It has the template's sound kit (clips, moods, levels, music) without the old film's per-shot sound events.

**Why this priority**: copying helpers by hand brought back the old shaky camera. The per-shot events point to shots that do not exist in a new film.

**Independent Test**:
1. Make a fake film with `kinds.tsx`, `inserts.tsx` and a `sound` block that has clips, moods, levels, music and events.
2. Save it as a template, then open a new film from the template.
3. Expected: the new film has both helper files byte for byte. Its `sound` has clips, moods, levels and music, and no events. It has no `shots.tsx` from the source film.

**Acceptance Scenarios**:

1. **Given** a film with helper files `kinds.tsx` and `inserts.tsx` under `episode/`, **When** it is saved as a template, **Then** both are kept in the template, and `shots.tsx` is not.
2. **Given** a template with helper files, **When** a new film is opened from it, **Then** the new film's `episode/` has those helper files.
3. **Given** a film whose `sound` has `events`, **When** it is saved as a template, **Then** the template's `sound` has no `events`, and the other sound keys are kept.
4. **Given** a template saved with helper files, **When** its STYLE.md is read, **Then** it lists each helper file with its exported names.

### Edge Cases

- A film with no helper files: the template is the same as today.
- A helper file that loads `public/` files (`staticFile(...)`): saved with a warning, like `index.tsx` and `parts.tsx` today.
- Re-saving a template with `--force` from a film with fewer helpers: the template holds only the new film's helpers (no stale files).
- Files that are film data, not code (`timeline.json`, `words.json`, `chapters.json`, `episode.json` itself): never copied as helpers.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Saving a template MUST keep every `.ts`/`.tsx` file of the film's `episode/` except `shots.tsx`, as it is.
- **FR-002**: Opening a new film from a template MUST copy those files into the new film's `episode/`. The starter `shots.tsx` and timeline stay as today.
- **FR-003**: The template's `sound` MUST NOT contain `events`. All other sound keys are kept as they are.
- **FR-004**: The template record and STYLE.md MUST list the helper files and the names each one exports.
- **FR-005**: A helper file that uses `public/` files MUST give the same warning as `index.tsx` and `parts.tsx`.
- **FR-006**: After the change, `bunker-days` MUST be saved again from `thousand-days`, so that it carries the calm camera.

## Success Criteria *(mandatory)*

- **SC-001**: In the fake-film test, a film opened from a template has 100 % of the source's helper files, the same bytes, and 0 per-shot sound events.
- **SC-002**: A new film opened from the re-saved `bunker-days` builds (types pass) without copying any file by hand.
- **SC-003**: The re-saved `bunker-days` holds 0 sound events and the calm `Move` (float of a few px, push ≤ 8 %).
- **SC-004**: All five suites pass.

## Assumptions

- Helper files are code shared by a film's shots and fit the template's look. Shot code itself lives in `shots.tsx` and stays with the film.
- `sound.clips` and `sound.music` name clips in the shared library (`$STUDIO_DATA/remotion`), not files of the film, so they can travel.
- The starter `shots.tsx` of `tools/remotion/template/` does not import the helpers. It still builds, and the helpers are there for Claude to use.
