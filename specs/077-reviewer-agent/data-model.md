# Data model: Agent duyệt

- `film.json → reviewer`: `{on: bool, steps: [kind…]}` (a film without film.json: `.check/reviewer.json → settings`). Absent = the job's input `reviewer` (New film box), else off.
- Review doc → `reviewer`: `{state: running|done|error, verdict: approve|notes|ask, items: [{id, group: tech|ux|craft,
  result: pass|fail|unsure, why}], notes: [{target, text}], questions: [{text, options[], recommend}], fingerprint,
  at, round, error?}`.
- Review decision → `source: "reviewer"`, `by: "reviewer"`.
- `.check/reviewer.json`: `log[]` of verdicts `{review, kind, verdict, fingerprint, at, items_failed}`, `rounds{kind: n}`,
  `undone{kind: fingerprint}` (checks.json → reviews keeps only its own keys, so the reviewer's book is its own file).
- Approvals made by the reviewer keep the existing shape with `by: "reviewer"`, `source: "reviewer"` (the step itself and its `camera@`, `actions@`, `board@`, `video@`, `design@` items).
- Checklist file `tools/runner/checklists/<kind>.md`: headings Tech / UI-UX / Craft, items `- [id] what to check —
  how to see it`.
