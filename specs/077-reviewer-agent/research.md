# Research: Agent duyệt

## R1 How the reviewer runs
- **Decision**: a `claude -p` call from the worker process, like `filmcheck/editor.py`: `--json-schema` verdict,
  `--tools Read,Bash`, `--allowedTools` limited to `Read` and `Bash(sh <studio> <read-only commands>:*)`,
  `--no-session-persistence`, `models.current()` (Opus), proxy env in online mode, cwd = the job folder.
- **Rationale**: independent from the maker (no shared session, no maker log), schema-checked output, same account
  routing and quota as every studio call. No container: it only reads.
- **Alternatives**: a second agent inside the job container (shares the maker's context: rejected, FR-001); an
  Agent SDK subagent of the maker (not independent).

## R2 What the reviewer sees
- **Decision**: the prompt gives the review kind, its summary, the film path, the step's checklist file and the
  status commands that list the evidence (e.g. `remotion camera status <film>`, `remotion actions status`,
  `board status --part`, `video status`, `remotion animatic status`, `workflow status`). Evidence is pictures and
  numbers: flipbooks, frames `camera/frames/S#-{a,b}.jpg`, part video frames extracted by
  `sh bin/studio reviewer frames <film> <video> --every 2` (new read-only helper writing to a temp dir), loudness and
  word margins from the step's report. No audio file is ever given to the model.
- **Rationale**: the same evidence the owner sees on the page, Sonniss rule kept.

## R3 Applying a verdict
- approve → `reviews.decide(rid, "approve", source="reviewer", by="reviewer", base=<fingerprint seen>)`; any
  existing check refusal is kept and turns into an "ask" with the refusal text.
- notes → for each note the step's op in `edit.py` (`rmcam-note-add`, `rmact-note-add`, `rmanim-note-add`,
  `board`/`video` note ops, `design` note op) with `by: "reviewer"`, then `decide(rid, "revise", note="")` so the worker
  wakes Claude like "Send notes to Claude". Steps with no note op (script, voice, mix, publish): the notes go as the
  revise note text.
- ask → the verdict is stored on the review (`reviewer` field) and shown; the review stays open for the owner.
- **Rounds**: `checks.json → reviews.reviewer_rounds[<kind>]` counts revise decisions by the reviewer since the last
  owner decision or approval of that kind; at 2 the next verdict "notes" becomes "ask" (FR-007).

## R4 When the reviewer runs
- Worker `tick` → `run_reviews()`: open reviews of running/waiting film jobs, no decision, kind ≠ question, reviewer on
  for film and kind, not already reviewed at this content fingerprint, not marked "owner undid at this fingerprint".
  One at a time (a thread); timeout 15 min; result dropped if the review got a decision meanwhile or the fingerprint
  changed (FR-010, edge case).

## R5 Owner control
- `film.json → "reviewer": {"on": true, "steps": ["animatic", "camera", "actions", "board", "video", …]}` (default all
  steps of the workflow except question). CLI `sh bin/studio reviewer on|off|status <film> [--steps a,b]`; the job
  page has a toggle; New film → Remotion has a box.
- Undo: `POST /reviews/{id}/undo-reviewer` removes the approvals the reviewer made in that decision
  (`checks.json` approved entries with `by: reviewer` and that review id), records `reviewer_undone[kind]=fingerprint`,
  and opens a new review request of the same kind for the job.
