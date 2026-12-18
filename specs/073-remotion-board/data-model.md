# Data model

## Board (`board/checks.json`, shared with AE)
`{version, round, engine: "ae"|"remotion", shots: {S#: Shot}, sent_at}`

## Shot (Board row)
- `still`: `board/S#.jpg` (Remotion: the flipbook strip)
- `frames`: Remotion only, list of absolute frame numbers drawn (4–6)
- `src_sha`: AE source hash · Remotion self-check sig (12 hex)
- `items`: `{item: {ok, level, note, at, by}}`; items from `boardcheck.items_for(engine)`
- `built_at`, `checked_at`, `previous`
- State: `missing → built (unchecked) → checked (pass|fail) → sent → approved`; any sig change → back to `built` (stale)

## Check item
`id → (level block|remind, machine, what)`; Remotion adds `contact, cause, task, place` (block).

## Note (`board/notes.json`, pins)
`{id, shot, x%, y%, text, by, at, replies[], done, lot}`; unchanged.

## Approval
`points` record `approved.board = {at, by, fingerprint}`; fingerprint = hash of all shot sigs → a later change makes it stale.
