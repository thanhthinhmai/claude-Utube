# UI contract: selection mode (Films, My styles)

Online mode only. Element ids are used by the browser test.

| Element | Selector | Behaviour |
|---|---|---|
| Select button | `#sel-start` | shown only when the page has selectable items |
| Card tick | `.card[data-sel]` (+ class `picked`) | in selection mode, click toggles; films in progress are not cards in the grid, so never selectable |
| Bar | `#sel-bar` | `#sel-count` text "N selected", `#sel-all`, `#sel-del` (disabled at 0, text "Delete N"), `#sel-cancel` |
| Confirm | `window.confirm` | text lists names and "cannot be undone"; cancel → no request |
| Result | `#sel-msg` after reload | "Deleted N." and, per kept item, "<name>: <reason>" |

Requests: `DELETE /api/v1/films/{name}` or `DELETE /api/v1/styles/{slug}`; 204 or 404 → deleted; other → kept with `error.message`.
