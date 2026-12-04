# Feature Specification: Guide: how to work with the studio

**Feature Branch**: `057-guide`

**Created**: 2026-12-04

**Status**: Draft

**Input**: User description: "Làm tính năng Guide để hướng dẫn cách làm việc với agent, làm việc với app, tạo video với remotion, cách học 1 kênh mới, cách làm 1 video, workflow tạo 1 video như video 1000 days". Decisions 2026-12-04: written in Vietnamese; shown in the app and kept as Markdown files in the repo, so an agent can read the same text.

Today the know-how lives in skills, CLAUDE.md files, specs and handoff notes, written for Claude and spread over dozens of files. A person who opens the app has no page that says how to learn a channel, make a video, or what the steps of a long episode like `thousand-days` were.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A person reads how to do a task in the app (Priority: P1)

The owner or a member opens "Guide" in the app, sees the list of articles, and reads one from start to end, following links between articles.

**Why this priority**: it is the feature: one place, in the person's language, for the main ways of working.

**Independent Test**:
1. Open the app, click "Guide".
2. Expected: a list of 7 articles in a fixed order; clicking one shows it; a link to another article opens that article in the app.

**Acceptance Scenarios**:

1. **Given** a signed-in person, **When** they click "Guide" in the menu, **Then** they see the articles, in order, each with its title and a one-line summary.
2. **Given** the list, **When** they open an article, **Then** its text, headings, tables, lists and command blocks are shown, and the article stays in the list beside it.
3. **Given** an article that links to another one, **When** the link is clicked, **Then** the other article opens inside the app.
4. **Given** an article address that does not exist, **When** it is opened, **Then** the app says the article does not exist.

The 7 articles:
1. Getting started (what the studio is, the two ways to work: app or chat).
2. Working with the agent (Claude Code chat in the project, what to say, review stops, packing a session; outside agents through a token, MCP and the API docs).
3. Using the app (each page, review points, shot notes, Fix with Claude, replacing a film, accounts and settings).
4. Learning a new channel (in the app and by chat; what is measured, the two reviews, saving the style; setting up the channel and topics).
5. Making one video (choosing the engine, the shared steps from brief to delivery, in the app and by chat).
6. Videos with Remotion (files, commands, GPU render, fixing some shots, templates, the 8 What If steps).
7. The workflow of a long episode like "thousand-days" (each step with the real numbers of that film, the two credit stops, the traps met).

---

### User Story 2 - An agent reads the same guide (Priority: P2)

Claude (in chat, or an outside agent through the API) reads the guide to answer "how do I…" questions the same way the app shows it.

**Acceptance Scenarios**:

1. **Given** the project, **When** an agent opens the guide folder, **Then** each article is a Markdown file whose links to other articles work as relative file links.
2. **Given** an API token, **When** an agent lists the guide through the API, **Then** it gets the articles with their titles and can read each one.

---

### User Story 3 - The guide does not point at things that are gone (Priority: P3)

**Acceptance Scenarios**:

1. **Given** an article that names a studio command, **When** the test suite runs, **Then** it fails if that command does not exist.
2. **Given** an article that links to another article, **When** the test suite runs, **Then** it fails if the target does not exist.

### Edge Cases

- An article name with path tricks (`../`, other characters): refused, nothing outside the guide folder is read.
- Raw HTML inside an article: shown as text, never run.
- The studio in local mode (no accounts): the guide opens the same way.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The guide MUST be a folder of Markdown files in the project, one per article, in Vietnamese, ordered by a number in the file name.
- **FR-002**: Each article MUST start with its title as the first heading and a one-line summary as the first paragraph.
- **FR-003**: The app MUST have a "Guide" menu item for signed-in people, a list page and an article page.
- **FR-004**: Links between articles MUST work both as relative file links in the folder and as app links in the page.
- **FR-005**: The API MUST list the articles (name, title, summary) and return one article as safe HTML, for anyone signed in (token or session), and be described in the API docs (specs/056).
- **FR-006**: Article names MUST be checked so that nothing outside the guide folder can be read.
- **FR-007**: A test MUST fail when an article names a studio command that does not exist, links to a missing article, or lacks a title or summary.
- **FR-008**: Article 7 MUST give the real figures of `thousand-days` (chapters, shots, voice length, motion numbers, loudness) and the steps in the order they were done.

## Success Criteria *(mandatory)*

- **SC-001**: 7 articles, each reachable from the menu in ≤ 2 clicks.
- **SC-002**: 100 % of `sh bin/studio <command>` mentions in the guide name an existing command (test).
- **SC-003**: 100 % of links between articles resolve, in the files and in the app (test).
- **SC-004**: All five suites pass, including the API docs test with the new operations.

## Assumptions

- The guide is read-only in the app; it is edited as files in the repo, like the rest of the docs.
- The guide ships with the desktop app, because the core is built from the whole repo.
- Figures in article 7 come from `films/thousand-days/HANDOFF.md` and the user's decisions of 2026-12-04 (calm camera, motion gate exempted by the user).
