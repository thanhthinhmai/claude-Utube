# Tasks: Remotion templates carry helper files and sound kit

## Phase 1: User Story 1 (P1)
- [X] T001 [US1] Tests in tests/remotion/test_templates.py: helpers are saved byte for byte and shots.tsx is not; template.json → helpers lists the exports; STYLE.md lists them; sound.events is dropped and the other sound keys are kept; new_from copies the helpers; a staticFile in a helper gives a warning; a --force re-save without helpers leaves none
- [X] T002 [US1] tools/remotion/templates.py: helper_files, exports, the save copy and warning, meta helpers, _episode_settings without events, the STYLE.md section, the new_from copy, the module docstring
- [X] T003 tools/remotion/CLAUDE.md: the template line mentions the helper files and the sound without events

## Phase 2: Polish
- [X] T004 Run the five suites
- [X] T005 Save bunker-days again from thousand-days (`remotion template save thousand-days bunker-days --force`); check 0 events and the calm Move; open a scratch film from it and check that the types pass; remove the scratch film
