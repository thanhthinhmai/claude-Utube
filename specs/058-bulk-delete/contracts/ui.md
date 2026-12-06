# UI contract: selection mode (Films, My styles)

Online mode only. Element ids are used by the browser test.

| Element | Selector | Behaviour |
|---|---|---|
| Tick box | `.card[data-sel] .sel-box` (role checkbox; card gets class `picked`) | visible on hover (always on touch); grid gets `selecting` while ≥ 1 ticked, then all boxes show and a card click toggles; films rendering have no box |
| Bar | `#sel-bar` | above the grid, sticks to the top when scrolling (changed 2026-12-06, was at the bottom); shown while ≥ 1 ticked: `#sel-count` "N selected", `#sel-all`, `#sel-del` ("Delete N"), `#sel-cancel` |
| Confirm | `window.confirm` | text lists names and "cannot be undone"; cancel → no request |
| Result | `#sel-msg` after reload | "Deleted N." and, per kept item, "<name>: <reason>" |

Requests: `DELETE /api/v1/films/{name}` or `DELETE /api/v1/styles/{slug}`; 204 or 404 → deleted; other → kept with `error.message`.
