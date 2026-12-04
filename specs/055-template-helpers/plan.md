# Implementation Plan: Remotion templates carry helper files and sound kit

**Branch**: `055-template-helpers` | **Date**: 2026-12-04 | **Spec**: [spec.md](spec.md)

## Summary
`templates.save` also copies every `episode/*.ts(x)` except `shots.tsx`, `index.tsx` and `parts.tsx`. These helper files are recorded in `template.json → helpers` as `[{file, exports}]` and get a STYLE.md section. The `staticFile` warning also covers them. `sound.events` is dropped from the kept settings. `new_from` copies the helpers. Then `bunker-days` is saved again from `thousand-days`.

## Technical Context
- **Language**: Python 3.12, `tools/remotion/templates.py`
- **Testing**: unittest, `tests/remotion/test_templates.py` (fake film from rmfake)
- **Constraints**: `tools/remotion/kit/`, `tools/remotion/wi/` and `lib/` are untouched
- **Scale**: 1 code file, 1 test file, docs (`tools/remotion/CLAUDE.md`), template data (`my-styles/bunker-days/`)

## Constitution Check
- I/IX: spec-kit, Light level. II: grounded on the case measured at thousand-days (215 events, the copied Move). IV: SC-001..004 are covered by tests and the suites. V: one function each for helpers and for dropping events. VI: `lib/` untouched. VII: Remotion engine only.

Gate: pass.

## Design
- `helper_files(ep_dir)`: sorted `*.ts`/`*.tsx` files, excluding `shots.tsx`, `index.tsx`, `parts.tsx`.
- `exports(src)`: names after `export const|let|function|type|interface|class|enum`, plus names in `export { a, b }`.
- `_episode_settings`: `sound` without `events`.
- `save`: copy the helpers, warn on `staticFile`, write `meta["helpers"]`. A `--force` re-save rebuilds the template in a temp dir, so no stale files are left.
- `_write_md`: a section "Tệp trợ giúp (N)" listing each file with its exports.
- `new_from`: copy the template's helper files as well (every `.ts`/`.tsx` in `remotion/episode/` except `index.tsx`/`parts.tsx`, which are already copied).
- Preview (found on the real save): shots reach parts through the helpers, so `_shot_uses` follows them with `film.helpers`/`_reach` (specs/054). `_helper_kinds` adds one frame per shot kind a shot calls (wide, macro, sch …), capped at 12 as before. bunker-days: 10 frames.
