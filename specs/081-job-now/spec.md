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

## User story 2 (P1): one list of steps (added 2026-12-23)
The job page of a film on the full workflow showed three different step lists: the Steps bar (the ten steps of
specs/026: Treatment … Render, Self-check), the Done-so-far tabs (Shots, Render, Self-check greyed), and the
workflow bar (Script → … → Publish). Only the last is the film's real order.

- FR-006: on a workflow film the Steps bar shows the workflow's ten steps, each with its state (approved and when,
  waiting for you, working now, next, locked, soon, must run again); a click opens that step's section.
- FR-007: the repeated workflow bar inside Done so far is gone there (the Steps bar shows it).
- FR-008: the Done-so-far tabs list only sections that can be opened, in the workflow's order.
- FR-009: "Stop for my review at" lists the workflow's steps; "If you change X" lists the later steps already made.
- Other films keep the page as before.

## Fix (2026-12-23): Camera stays approved when acting is added
The Camera approval of a scene hashed every shot's code, so the Actions step (acting written into shots.tsx) made an
approved Camera stale with the same camera. A scene's fingerprint is now its words, the camera the studio measured
on each shot (in steps a viewer sees: zoom 5 %, drift 25 px, travel 0.5 m) and the shots' lengths; a measure older
than the shots keeps the scene stale until it is measured again. Approvals made with the old fingerprint hold while
nothing changed. Test: tests/remotion/test_rmcamera.py::test_acting_keeps_the_camera_approved.

## Fix (2026-12-23): Actions stay approved when the Board fixes a sample shot
An action's fingerprint hashed its sample shot's whole code, so a Board fix (framing, props) made every action
stale. It is now the action's entry and its helpers' code; the sample shot counts only for an action written
inside the shot (no named helper or an "act:" part). Approvals, rounds and flipbooks from before hold while unchanged.
