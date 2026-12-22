# Plan 079: film jobs keep their work, failed jobs resume

**Spec**: [spec.md](spec.md) · **Level**: Nhẹ · Constitution 4.1.0: no conflict (I spec first, IV tests, V simple: no new table)

## Changes
1. **Cleanup keeps film folders** (US1). `tools/runner/worker.py` `clean()`: the work folder of a final job is removed
   after 1 h only when `kind != "film"`. Review time-out still ends the job "stopped" (folder kept). Learn jobs as before.
2. **Resume** (US2). `tools/studio/studio/reviews.py` `resume_job(job_id, by)`, beside `resend_cast`:
   film job, `failed|stopped`, app job (`"charged" in j`), work folder present; a job ended at the token limit needs
   `tokens < job_token_cap`. Sets `queued`, `Queued`, error cleared, `resume` = a message telling Claude to read
   `workflow status` and go on; log "Resumed by the owner". No charge change. The worker already resumes the stored
   `agent_session` from `resume`. API: `POST /api/v1/jobs/{id}/resume` in `api_online.py`, admin only.
   UI: "Resume this job" button in the job page aside (`web/app.js`) for admin, film, failed/stopped.
3. **Reviewer tokens apart** (US3). `proxy.issue(job_id, reviewer=True)` gives a token with prefix `sk-job-rv-`;
   `reviewer.env_for` uses it. In `forward`, a reviewer token skips the cap check and `charge` records the call with
   `via` + `+reviewer` and `quotas.record_call(..., count=False)`: added to `j["reviewer_tokens"]`, not `j["tokens"]`,
   so the cap never trips on it. `job_usage` returns `tokens` without reviewer calls and `reviewer_tokens`; the job
   header shows both.

## Tests
- `tests/online/`: clean keeps film folders (failed/stopped/timed-out), removes a learn folder; resume rules and
  refusals; reviewer token recorded apart, cap unaffected.
- Run the 5 suites (run.sh, filmcheck, ui, remotion, online).
