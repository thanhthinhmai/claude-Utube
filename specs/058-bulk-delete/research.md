# Research: 058-bulk-delete

## R1 Bulk endpoint or one request per item
- Decision: one `DELETE` per item from the page, in sequence.
- Rationale: the endpoints already hold the safety rules (in-use check, catalog line removal for styles); per-item results give per-item reasons for free; no API or API-docs change (specs/056 drift test stays green).
- Alternatives: `POST /films/delete {names}` — one round trip but duplicates rules and adds a documented endpoint for a local app where latency does not matter.

## R2 Selection UI
- Decision (changed 2026-12-05 at the user's request, was a "Select" button): a tick box shows on the card under the pointer; once one is ticked the grid is in selection mode, every card shows its box, clicking a card toggles it, links inside the card (base style link, Use button) are disabled; a sticky bar shows "N selected · Select all · Delete N · Cancel". Confirmation with the browser `confirm()` listing names (as the existing single delete does).
- Rationale: matches existing patterns (`confirm()` for deletes, `.my-card` clicks).
- Alternatives: always-visible checkboxes — clutter and accidental deletes.

## R3 404 during bulk
- Decision: a 404 counts as deleted (already gone, spec edge case); 409 `in_use` and other errors are listed as kept with the server message.
