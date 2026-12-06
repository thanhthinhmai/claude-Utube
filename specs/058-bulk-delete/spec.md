# Feature Specification: Delete several films or styles at once

**Feature Branch**: `058-bulk-delete`

**Created**: 2026-12-05

**Status**: Draft

**Input**: User description: "Làm tính năng chọn 1 hoặc nhiều films hoặc style trong my styles để có thể xóa được". Level: Light.

Today a film can be deleted only one at a time, from its own page, and a style in My styles cannot be deleted from the app at all, although the studio already knows how to delete both safely (it refuses a film or style that an unfinished job is using). Clearing out test films and old styles means many clicks or the command line.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Select and delete films or styles (Priority: P1)

On the Films page or the My styles page, the person ticks the box that shows when pointing at a card; once one is ticked every card shows its box, and the person ticks more (or all of them), presses Delete, confirms once, and the chosen items are gone from the page.

**Why this priority**: it is the whole feature.

**Independent Test**:
1. Open the app with 3 test films and 2 test styles.
2. Films page → point at a film, tick its box → tick a second film → Delete 2 → confirm.
3. Expected: the 2 films are gone from the page and from disk; the third is still there. Same on My styles with 1 or 2 styles.

**Acceptance Scenarios**:

1. **Given** the Films or My styles page with items, **When** the pointer is over a card, **Then** that card shows a tick box; other cards show none and there is no "Select" button.
2. **Given** one box ticked, **Then** every selectable card shows its box, clicking a card ticks it instead of opening it, and a bar shows how many are ticked with "Select all", "Delete" and "Cancel"; when the last tick is removed, the boxes and the bar go away.
3. **Given** N items ticked, **When** "Delete" is pressed, **Then** one confirmation lists the names and says it cannot be undone; cancelling deletes nothing.
4. **Given** the confirmation is accepted, **When** deletion finishes, **Then** the page reloads without the deleted items and says how many were deleted.
5. **Given** some ticked items are in use by an unfinished job, **When** deletion runs, **Then** the others are still deleted and the page names each item that was kept and why.
6. **Given** "Cancel" is pressed, **Then** ticks are cleared, the bar goes away, and clicking a card opens it again.

### Edge Cases

- A film still rendering or being made (shown under "In progress") cannot be ticked.
- An item already deleted elsewhere (another tab) counts as gone, not as an error that blocks the rest.
- A deleted style disappears from the style catalog that the film agent reads, as with the existing single delete.
- Deleting a film removes the account's copy only; a hard link elsewhere (the owner's library, specs/014) keeps its own data.
- On a touch screen (no pointer to hover), the boxes stay in sight.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Films page and the My styles page MUST show a tick box on a card when it is pointed at, show all boxes while at least one is ticked, and then a bar above the cards (staying in sight when scrolling) with a live count, "Select all", "Delete" and "Cancel". (Changed 2026-12-05: the "Select" button was dropped.)
- **FR-002**: Deletion MUST ask for one confirmation that names every chosen item and says it cannot be undone.
- **FR-003**: Each chosen item MUST be deleted with the same rules as the existing single delete: an item used by an unfinished job is kept, and the person is told.
- **FR-004**: One failed item MUST NOT stop the others; at the end the page shows how many were deleted and lists each kept item with its reason.
- **FR-005**: Films in progress MUST NOT be selectable.
- **FR-006**: The feature is offered where the existing film delete is offered (the app, signed in); the read-only local viewer of the project folder gets no delete.
- **FR-007**: Only the signed-in account's own films and styles can be deleted, as today.

## Success Criteria *(mandatory)*

- **SC-001**: Deleting 5 films takes 5 ticks, one Delete and one confirmation (7 clicks), against 5 page visits today.
- **SC-002**: In a test with 3 items, one of them used by an unfinished job, exactly 2 are removed from disk and the page names the third with its reason.
- **SC-003**: A style deleted from the app no longer appears on My styles or in the style catalog file.
- **SC-004**: Cancelling the confirmation leaves every item on disk unchanged.

## Assumptions

- No undo or recycle bin: deletion is final, as for the existing film delete.
- No new server endpoint: the page deletes the chosen items one by one through the existing delete actions, so the API and its docs (specs/056) do not change.
- Channel films, sets, cast and the style library (lemo-opuscar) are out of scope.
