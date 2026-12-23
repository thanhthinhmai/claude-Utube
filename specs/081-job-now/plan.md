# Plan 081

- `tools/studio/studio/activity.py` (new): `now(j)` reads the last 256 KB of the newest Claude session file in the
  job folder (`.home/.claude/projects/*/*.jsonl`), takes the tool uses, maps each to a fixed phrase (studio
  sub-commands first, then Edit/Write/Read by kind of file, WebSearch, thinking), and the stage from
  `filmcheck.workflow.next_step` (label) or the job's step. Cached by file size + mtime.
- `server.py` GET /jobs/{id}: `j["now"] = activity.now(j)` when the job is running.
- `web/app.js`: `stepHtml` draws the Now panel (pulsing dot, stage, phrase, for how long, just before); the
  Steps rail head shows "Working now: <stage>" and marks that step.
- `web/style.css`: the pulse dot.
- Tests: `tests/online/test_job_now.py`.
