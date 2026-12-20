# Tasks: Agent duyệt (reviewer)

## Phase 1: Setup
- [X] T001 Settings and logs in `tools/filmcheck/reviewerset.py` (film.json → reviewer, rounds, undone, log) + CLI `reviewer on|off|status` in bin/studio.
- [X] T002 [P] Checklists `tools/runner/checklists/{script,voice,design,animatic,camera,actions,board,video,mix,publish}.md` (tech / UI-UX / craft, from Board 15 items, What If 11, Camera words↔measure, cut rules, motion gate, sound rules).

## Phase 2: Foundational
- [X] T003 `tools/runner/reviewer.py`: verdict schema, prompt (kind, summary, film, checklist, evidence commands, Sonniss/no-audio rule), `run()` via claude -p (Opus, proxy env, read-only tools), `fake` runner; `reviewer frames` helper.

## Phase 3: US1 Approve when clean (P1)
- [X] T004 [US1] Worker `run_reviews()` in tick: pick open reviews (kind ≠ question, reviewer on, not reviewed at fingerprint, not undone), one thread, timeout, drop when decided or changed.
- [X] T005 [US1] Apply approve through `reviews.decide(source="reviewer", by="reviewer")`; refusal → ask with the refusal text; log in checks.json.
- [X] T006 [US1] Tests with the fake runner (approve path, owner decision wins, fingerprint changed → dropped).

## Phase 4: US2 Notes and rounds (P1)
- [X] T007 [US2] Apply notes through each step's note op (`by: reviewer`) then revise; steps without notes: revise text.
- [X] T008 [US2] Round limit 2 → ask; reset on owner decision or approval. Tests.

## Phase 5: US3 Ask (P1)
- [X] T009 [US3] Store verdict on the review; app shows "Reviewer asks" (questions, options, recommendation, items). Tests.

## Phase 6: US4 Owner control (P2)
- [X] T010 [US4] `POST /reviews/{id}/undo-reviewer` and `PUT /jobs/{id}/reviewer`; undone fingerprint respected. Tests.
- [X] T011 [US4] App: verdict block, "Approved by reviewer", undo button, toggle on the job page and New film → Remotion. Browser test.

## Phase 7: US5 Pilot and polish (P2)
- [X] T012 [US5] Worker prompt text for reviewer notes (Claude answers reviewer notes like owner notes).
- [X] T013 Docs: CLAUDE.md, film-make skill, tools/CLAUDE.md, docs/guide/06; apidocs for the two routes.
- [ ] T014 All 5 suites; pilot on coin-flip with the reviewer on (count owner clicks for SC-001).
