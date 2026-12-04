# Feature Specification: API docs an agent can work from

**Feature Branch**: `056-api-docs`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "làm thêm tính năng api docs để cho agent làm việc với api như project creative tool (neb-creative-tool)".

Today the studio already has API tokens, an MCP server and a raw API reference (specs/009). But the reference is what the code gives by itself: 122 operations, none grouped, 96 with no description, no word on how sign-in, errors, credits, long jobs or retries work. An agent reading it has to guess. neb-creative-tool's docs show the target: grouped in the app's menu order, every operation explained, a page of conventions and rules for agents first, money-spending calls marked, and a check that keeps the docs in step with the code.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - An agent reads the reference and works without guessing (Priority: P1)

A person gives an agent (Claude Code or a script) a token and the reference address. The agent reads the reference once and can then:
- find the operation it needs by group (jobs, films, reviews, channels…),
- know what each operation does, who may call it, what it costs, and what it answers,
- know the shared rules: how to sign in, the error shape, long jobs (poll, do not wait), retries with an idempotency key, upload and download links.

**Why this priority**: it is the whole point: agents work through the API, and an unexplained reference makes them guess.

**Independent Test**:
1. Open the studio's reference with a token.
2. Expected: every operation sits in a named group, has a one-line summary and a description, and the reference opens with conventions, sign-in and "for agents" sections.

**Acceptance Scenarios**:

1. **Given** the reference, **When** an agent lists its operations, **Then** each has a group from a fixed list, a summary and a description.
2. **Given** the reference, **When** it is read, **Then** its introduction states: the base path, the error shape, sign-in by token and by browser session, roles, the paths a token can never use, long jobs and polling, idempotency keys, upload and download links, and the MCP server.
3. **Given** an operation that uses a film or learn credit, **When** it is read, **Then** it is marked paid and states that a token needs "may spend" and that an idempotency key prevents double work.
4. **Given** an operation that starts Claude work without using a credit (fix, score topics…), **When** it is read, **Then** its description says so.
5. **Given** the groups, **When** the reference is shown, **Then** they appear in the order of the app's menu.

---

### User Story 2 - A person reads and tries the API in the browser (Priority: P2)

The owner or a member opens "API docs" from the app, reads the groups and tries calls.

**Acceptance Scenarios**:

1. **Given** a signed-in person, **When** they open the app, **Then** an "API docs" link is in the top menu and opens the readable reference.
2. **Given** the readable reference, **When** a person pastes a token in Authorize and reloads, **Then** the token is kept.
3. **Given** the readable reference, **When** a person types in its filter box, **Then** groups are filtered by name.

---

### User Story 3 - The docs cannot drift from the code (Priority: P2)

A developer adds or removes a route.

**Acceptance Scenarios**:

1. **Given** a new route with no written docs, **When** the test suite runs, **Then** it fails and names the route.
2. **Given** written docs for a route that no longer exists, **When** the test suite runs, **Then** it fails and names it.

### Edge Cases

- A path no token may use (token admin, user admin, Claude accounts, own password and account): left out of the reference served to agents, as today.
- The studio in local mode (no accounts): the reference still opens, with the same groups and descriptions.
- A docs file with a broken entry: the reference still opens from the code's own data, and the test names the file.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: Every API operation MUST belong to exactly one group from a fixed list, shown in the app's menu order, each group with a one-line description.
- **FR-002**: Every API operation MUST have a summary (one line) and a description that says what it does, who may call it (anyone signed in, owner only, public, link-is-the-key) and what it answers.
- **FR-003**: The reference MUST open with sections: Conventions, Errors, Authentication, For agents.
- **FR-004**: Operations that use a film or learn credit MUST be marked paid, with the "may spend" and idempotency rules. Operations that start Claude work without a credit MUST say so in their description.
- **FR-005**: The reference MUST describe both sign-in methods (token, session) so that "Authorize" accepts a token.
- **FR-006**: The readable page MUST keep the pasted token across reloads, link to each operation, and have a filter box.
- **FR-007**: The app MUST show an "API docs" link in the top menu for signed-in people.
- **FR-008**: A test MUST fail when an operation has no written docs, or written docs name an operation that does not exist, or an operation's group is not in the list.
- **FR-009**: The API's behaviour MUST NOT change: only its description.
- **FR-010**: The written docs MUST live in files separate from the route code, one file per group, so they can be edited without touching the code.

## Success Criteria *(mandatory)*

- **SC-001**: 100 % of operations have a group, a summary and a description of at least 40 characters (today: 0 % grouped, 21 % described).
- **SC-002**: The reference's introduction covers the 10 topics of US1 scenario 2 (checked by the test).
- **SC-003**: 100 % of credit-using operations are marked paid.
- **SC-004**: Adding one undocumented route makes the docs test fail with its method and path.
- **SC-005**: All five suites pass.

## Assumptions

- The groups follow the app's menu: Jobs, Reviews, Films, Film notes & sound, Cast, Channels, Topics, Lessons, Styles & library, Measurements, Uploads & downloads, Account, Auth, Owner settings, Users, Sound library, After Effects bridge, System. Token admin and Claude accounts have no group: no token may use them, so the reference served to agents leaves them out (specs/009).
- The only credit-using operation today is making a job (film, revision, learn).
- The readable page keeps loading its viewer from the public CDN, as today.
