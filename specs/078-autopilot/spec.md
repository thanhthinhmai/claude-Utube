# Spec 078: Autopilot (agent điều phối)

**Status**: approved by the owner 2026-12-20 ("Ok làm đi") · **Level**: Nhẹ · builds on 077 (reviewer agent)

## User story (P1)
The owner wants a film made on the app to go to the end without them. The reviewer agent (077) approves clean steps
and sends notes, but stops and asks when unsure, after 2 rounds of notes, or when a step before it is stale. The
autopilot answers those asks for the owner, using the reviewer's own recommendation, so the job goes on.

**Acceptance**
1. Reviewer verdict "ask" on an open review point, autopilot on → within one worker tick the review is decided:
   approve when nothing failed and the recommendation is to approve; otherwise "revise" with a note that lists the
   failed items, the questions and the recommendations, and tells Claude to rebuild and resend any stale step first.
2. A reviewer error on a review → the autopilot lets the reviewer try once more; a second error waits for the owner.
3. A reviewer turn stuck "running" over 30 min → reset so it runs again.
4. At most 3 autopilot decisions per step since its last approval; the 4th time the step waits for the owner (log).
5. Never: question reviews (credits, content questions from Claude), qc exceptions, `film replace`, merges.
6. Owner control: on/off per film (`reviewer autopilot on|off <film>`, a box in the Reviewer panel); owner decisions win.

## Success criteria
- SC-001 coin-flip goes from Actions to the master with no owner click except credit questions.
- SC-002 tests cover approve, revise, the cap, question reviews untouched, error retry, stuck reset.
