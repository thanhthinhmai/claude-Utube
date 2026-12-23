# Spec 081: the job page says what the studio is doing now

**Level**: Light · **Branch**: 079-keep-film-jobs (with 079, 080) · **Date**: 2026-12-23

## Problem
After the owner approves a step, the job page shows only "Resumed" until Claude reports the next stage. Claude can
work for many minutes (planning shots, reading the kit, drawing) without a new line, so the page looks frozen and
the owner cannot tell whether the film moved on.

## User story (P1)
As the studio owner or a customer watching a film job, I see at a glance which step the film is on and what the
studio is doing right now, in plain words, updated every few seconds, so I know it is working and where it is.

**Acceptance**
1. A running film job on the full workflow shows "Now: <step>" (the first step not yet passed: Design, Board, …),
   not "Resumed".
2. Under it, one plain sentence of what Claude is doing (for example "Planning the shots", "Drawing the designs",
   "Checking the voice"), how long it has been at it, and up to 3 things it did just before.
3. Nothing raw from Claude's session reaches the page (no commands, file paths or text): only fixed phrases.
4. When Claude has done nothing for over 5 minutes the panel says so in calm words (it may be thinking).
5. A job that is waiting for review, queued, done, failed or stopped shows the page as before.

## Requirements
- FR-001: the job (GET /jobs/{id}) carries `now` for a running film job: `{stage, doing, since, last_at, recent}`.
- FR-002: `doing` comes from the last tool Claude used, mapped to a fixed phrase; unknown tools → "Working".
- FR-003: `stage` is the film's workflow step (specs/076); for other films the job's own step.
- FR-004: reading the activity takes under 50 ms for a session file of tens of MB (only its end is read).
- FR-005: the Steps bar marks the step the film is on as "Working now".

## Success criteria
- SC-001: on the running "rained upward" job the page shows "Now: Design" and a phrase that matches what the
  session is doing, refreshed within 5 s.
- SC-002: tests: phrases for studio commands, edits and reads; no raw text; stale after 5 minutes; no `now` when
  the job is not running.
