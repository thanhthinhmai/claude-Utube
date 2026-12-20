# Quickstart: Agent duyệt

1. `sh bin/studio reviewer on coin-flip` (in the job folder of the app's coin-flip).
2. Send any step for review; within 10 min the review shows the reviewer's verdict.
3. Clean step → "Approved by reviewer", the job goes on. Faulty step → reviewer notes pinned, Claude fixes.
   Doubt → "Reviewer asks" with options on the review page.
4. Undo: on the step's page, "Undo reviewer approval".
5. Tests: `sh tests/ui/run.sh`, `sh tests/online/run.sh` (fake reviewer), plus the other suites.
