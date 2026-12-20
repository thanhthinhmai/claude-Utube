# CLI and API: Agent duyệt

- `sh bin/studio reviewer on <film> [--steps camera,actions,board,video]` · `reviewer off <film>` · `reviewer status <film>`
  (settings, rounds, last verdicts).
- `sh bin/studio reviewer frames <film> <video> [--every 2] [--out DIR]`: read-only frames of a video for the reviewer.
- Tests: `STUDIO_REVIEWER_FAKE=<verdict.json>` makes `reviewer.run` read a verdict instead of calling Claude.
- API: `GET /api/v1/jobs/{id}/reviewer` (settings, rounds, undone, last verdicts).
- API: `POST /api/v1/reviews/{id}/undo-reviewer` (owner); `PUT /api/v1/jobs/{id}/reviewer` `{on, steps}`.
- Verdict JSON schema: `{verdict, items[], notes[], questions[]}` as in data-model.md; invalid twice → error state.
