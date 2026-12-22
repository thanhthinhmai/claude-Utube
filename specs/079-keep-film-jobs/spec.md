# Spec 079: Film jobs keep their work, failed jobs can resume

**Status**: approved by the owner 2026-12-22 ("ok xử lý đi") · **Level**: Nhẹ · builds on 076–078

## Why
On 2026-12-21, the coin-flip job used more than its 200 M token limit and became "failed". One hour later, the
studio's cleanup deleted the job's whole work folder: 3 days of work, 315 shots, Board and Video of 9 parts. There
was no way to resume a failed job except by hand, and most of the tokens came from the reviewer and autopilot turns.

## User story 1 (P1): a film job never loses its work by itself
The owner's film work stays on the machine until the owner deletes the job.

**Acceptance**
1. A film job that failed, stopped or finished more than 1 hour ago, or whose review waited past the review time
   limit, still has its work folder after the cleanup runs.
2. Jobs that are not films (style learning) are cleaned as before: their reference media go and their work folder is
   removed after 1 hour.
3. Deleting a film job (by the owner) still removes its folder.

## User story 2 (P1): resume a failed or stopped film job
The owner raises the token limit (or fixes what stopped the job) and presses "Resume" on the job page. The job goes on
from where it stopped, in the same Claude session, with no new charge.

**Acceptance**
1. A film job that is failed or stopped, still has its work folder and was charged shows "Resume" to the owner (studio
   owner or admin). Other jobs and other people do not see it.
2. Resume puts the job back in the queue; the worker continues the same Claude session; the log says
   "Resumed by the owner". No new credit is charged.
3. If the job stopped at its token limit and the limit is still not above what the job used, Resume is refused with a
   message that says to raise the limit first.
4. A job without its work folder is refused ("the work folder is gone").

## User story 3 (P2): reviewer and autopilot tokens do not count toward the job's limit
Tokens spent by the reviewer agent and the autopilot are shown on their own and are not added to the job's total
that the limit checks.

**Acceptance**
1. A reviewer turn on a job close to its limit does not make the job fail.
2. The job page shows the job's tokens and the reviewer's tokens separately.

## Success criteria
- SC-001 Tests: a failed, a stopped and a review-timed-out film job older than 1 hour keep their folder after a
  cleanup; a style job older than 1 hour loses it.
- SC-002 Tests: Resume of a failed film job puts it back in the queue with its session, charges nothing, and is
  refused for a non-owner, a missing folder and a limit not yet raised.
- SC-003 Tests: tokens of the reviewer are recorded apart and are not counted by the limit check.
- SC-004 coin-flip is made again on the app from the saved copy (`films/coin-flip`, `camera-book/`) with these rules
  on.

## Assumptions
- Disk space is the owner's to manage; a film job's folder is removed only when the owner deletes the job.
- "Owner" is the studio owner or an admin, as for other owner actions in the app.
