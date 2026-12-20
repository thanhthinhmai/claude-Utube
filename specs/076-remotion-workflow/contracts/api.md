# App API contract (wave 1)

All routes are under `/api/v1`. The auth and the note-writer rule are the same as the existing Board routes. Errors use `{error: {code, message}}`.

## Job view (`GET /jobs/{id}` → `film` block)
- `workflow`: `null` for old films, or:
  `{steps: [{id, label, state, open, items: [{id, state, approved_at}]}], next: "<step id>"}`.
- `design`:
  `{groups: {cast|sets|props: {state, round, sheets: [{id, name, item, uses, small, png, notes}]}}, notes_base}`.
- `video`:
  `{parts: [{id, shots, from, to, seconds, board_state, state, video, prev, rendered_at, stale_shots: []}], notes, notes_base}`.

## Design
- `POST /jobs/{id}/design/notes` with `{sheet, text, x, y, images: [name], base}` → 201 note. Exit 4 base → 409.
- `POST /jobs/{id}/design/notes/images`: the same as the Board images upload (≤ 4, size limit).
- `DELETE /jobs/{id}/design/notes/{nid}?base=`
- `POST /jobs/{id}/design/approve` with `{group, base}` → it runs `point approve <film> design@<group> --source ui`. It is refused (409) when the group is `waiting` on Claude, or when the step is not `open`.
- `POST /jobs/{id}/design/send`: "Send notes to Claude". It decides the open design review as `revise` with the open notes summary, so the worker resumes the agent (R8).

## Video per part
- `POST /jobs/{id}/video/notes` with `{part, t, text, x, y, images, base}`
- `POST /jobs/{id}/video/approve` with `{part, base}`. It is refused when the part video is stale or missing.
- `POST /jobs/{id}/video/render` with `{part}` → it queues `remotion part` as an edit action. It is refused when `board@<part>` is not approved.
- `POST /jobs/{id}/video/send`: "Send notes to Claude" for the parts with open notes.

## Files
- `donesofar.ALLOWED` adds `design/D\d+\.png`, `design/small/D\d+\.jpg`, `design/note-images/…`, `out/parts/[A-Za-z0-9_-]+(\.prev)?\.mp4` and `out/parts/note-images/…`.

## Worker resume prompts
- `design`: open `design note list`, fix `episode/design.tsx` and the film code it imports (never the shared kit), `design build <sheets>`, answer every note, never approve, `design send` + `review request --kind design`, end the turn. Groups without notes must stay approved.
- `video`: open `video note list`, fix the shots at the noted seconds, `board build` those shots, then `remotion part <film> <part>`, answer every note, never approve, send again.
