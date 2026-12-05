# Feature Specification: Delete several films or styles at once

**Feature Branch**: `058-bulk-delete`

**Created**: 2026-12-05

**Status**: Draft

**Input**: User description: "Làm tính năng chọn 1 hoặc nhiều films hoặc style trong my styles để có thể xóa được". Level: Light.

Today a film can be deleted only one at a time, from its own page, and a style in My styles cannot be deleted from the app at all, although the studio already knows how to delete both safely (it refuses a film or style that an unfinished job is using). Clearing out test films and old styles means many clicks or the command line.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Select and delete films or styles (Priority: P1)

On the Films page or the My styles page, the person turns on selection, ticks one or more cards (or all of them), presses Delete, confirms once, and the chosen items are gone from the page.

**Why this priority**: it is the whole feature.

**Independent Test**:
1. Open the app with 3 test films and 2 test styles.
2. Films page → Select → tick 2 films → Delete 2 → confirm.
3. Expected: the 2 films are gone from the page and from disk; the third is still there. Same on My styles with 1 or 2 styles.

**Acceptance Scenarios**:

1. **Given** the Films or My styles page with items, **When** the person presses "Select", **Then** each card shows a tick box, clicking a card ticks it instead of opening it, and a bar shows how many are ticked with "Select all", "Delete" and "Cancel".
2. **Given** nothing ticked, **When** the bar shows, **Then** "Delete" cannot be pressed.
3. **Given** N items ticked, **When** "Delete" is pressed, **Then** one confirmation lists the names and says it cannot be undone; cancelling deletes nothing.
4. **Given** the confirmation is accepted, **When** deletion finishes, **Then** the page reloads without the deleted items and says how many were deleted.
5. **Given** some ticked items are in use by an unfinished job, **When** deletion runs, **Then** the others are still deleted and the page names each item that was kept and why.
6. **Given** "Cancel" is pressed, **Then** selection ends, ticks are cleared, and clicking a card opens it again.

### Edge Cases

- A film still rendering or being made (shown under "In progress") cannot be ticked.
- An item already deleted elsewhere (another tab) counts as gone, not as an error that blocks the rest.
- A deleted style disappears from the style catalog that the film agent reads, as with the existing single delete.
- Deleting a film removes the account's copy only; a hard link elsewhere (the owner's library, specs/014) keeps its own data.
- Pages with no items show no "Select" button.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Films page and the My styles page MUST offer a selection mode with a tick box per card, "Select all", a live count, "Delete" and "Cancel".
- **FR-002**: Deletion MUST ask for one confirmation that names every chosen item and says it cannot be undone.
- **FR-003**: Each chosen item MUST be deleted with the same rules as the existing single delete: an item used by an unfinished job is kept, and the person is told.
- **FR-004**: One failed item MUST NOT stop the others; at the end the page shows how many were deleted and lists each kept item with its reason.
- **FR-005**: Films in progress MUST NOT be selectable.
- **FR-006**: The feature is offered where the existing film delete is offered (the app, signed in); the read-only local viewer of the project folder gets no delete.
- **FR-007**: Only the signed-in account's own films and styles can be deleted, as today.

## Success Criteria *(mandatory)*

- **SC-001**: Deleting 5 films takes one selection, one Delete and one confirmation (at most 8 clicks), against 5 page visits today.
- **SC-002**: In a test with 3 items, one of them used by an unfinished job, exactly 2 are removed from disk and the page names the third with its reason.
- **SC-003**: A style deleted from the app no longer appears on My styles or in the style catalog file.
- **SC-004**: Cancelling the confirmation leaves every item on disk unchanged.

## Assumptions

- No undo or recycle bin: deletion is final, as for the existing film delete.
- No new server endpoint: the page deletes the chosen items one by one through the existing delete actions, so the API and its docs (specs/056) do not change.
- Channel films, sets, cast and the style library (lemo-opuscar) are out of scope.
