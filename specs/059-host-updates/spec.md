# Feature Specification: Desktop updates from GitHub Releases through the Host

**Feature Branch**: `059-host-updates`

**Created**: 2026-12-07

**Status**: Draft

**Input**: User description: "App desktop tự cập nhật như dự án neb-creative-tool, không cần máy chủ license: máy Host tải bản mới nhất từ GitHub Releases (repo riêng tư) bằng GitHub token chủ xưởng nhập (lúc cài đặt hoặc trong cài đặt), lưu vào thư mục releases của Host; không có token thì chủ xưởng chép tệp bản phát hành vào thư mục đó bằng tay (khay › Updates › Releases folder). Host phát bản mới cho chính nó và cho các máy Client đã ghép đôi (specs/018). Windows tự tải ngầm (electron-updater, NSIS) và cài khi thoát app hoặc khi bấm "Restart to update"; macOS được báo và tải DMG (app chưa ký không tự thay được). Có trang tải bộ cài cho người trong xưởng (đã bỏ theo quyết định ngày 2026-12-07). Cơ chế license của specs/017 vẫn giữ nhưng tự cập nhật không còn phụ thuộc nó." Level: Full.

Today the desktop app updates itself only through the license server of specs/017, which needs a VPS, a repository variable and a signing secret. None of these exist, so no installed app has ever updated itself: every new version (most recently 0.3.3) has to be downloaded from GitHub and installed by hand on every computer. The sister project neb-creative-tool solves the same problem with no server: the studio's main computer (the Host) fetches new versions from the private GitHub repository with a token the owner gives it, keeps them in a local folder, and hands them to itself and to the team's computers.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The Host keeps itself up to date (Priority: P1)

The owner gives the Host app a GitHub token that can read the studio's private repository, once. From then on the Host notices a new release by itself, downloads it in the background, and on Windows installs it the next time the app quits (or at once with "Restart to update"). On macOS it says a new version is ready and opens the installer for the owner to drag into Applications.

**Why this priority**: the owner's own computer is the one that runs the studio; without it nothing else updates. It alone already removes the manual download and install.

**Independent Test**:
1. Install version N on a Windows Host, give it a token for a repository that has release N+1.
2. Wait for the first check (or choose "Check for updates" in the tray).
3. Expected: the tray shows "Restart to update (N+1)"; choosing it, or quitting and starting the app again, runs version N+1 with the studio's data unchanged.

**Acceptance Scenarios**:

1. **Given** a Host with a valid token and a newer release on GitHub, **When** the app checks, **Then** the release's files for this system are saved in the Host's releases folder and the owner is told a new version is ready.
2. **Given** a Windows Host with a downloaded newer version, **When** the owner quits the app (no job running) or chooses "Restart to update", **Then** the new version installs without questions and the app starts again on it.
3. **Given** a macOS Host with a downloaded newer version, **When** the owner is told, **Then** they can open the installer from the message and are told to drag the app into Applications.
4. **Given** no newer release, **When** the owner chooses "Check for updates", **Then** the app says it already runs the newest version.
5. **Given** a token GitHub refuses (wrong, expired, no access to the repository), **When** the app checks, **Then** the owner sees a short reason in plain words and where to change the token; the app keeps working on its current version.

---

### User Story 2 - Paired team computers update from the Host (Priority: P2)

A Client computer paired with the Host (specs/018) asks the Host, not GitHub, for new versions. It needs no token of its own. When the Host has a newer version in its releases folder, a Windows Client downloads it from the Host and installs it on quit or "Restart to update"; a macOS Client is told and gets the installer.

**Why this priority**: the team's computers are the many manual installs today, but they depend on the Host having the release first.

**Independent Test**:
1. A Host whose releases folder holds version N+1; a Windows Client on version N paired with it.
2. On the Client, choose "Check for updates".
3. Expected: the Client downloads N+1 from the Host, shows "Restart to update (N+1)", and runs N+1 after a restart; the Client never contacts GitHub.

**Acceptance Scenarios**:

1. **Given** a paired Client and a Host with a newer version, **When** the Client checks, **Then** it downloads the version from the Host over the pinned connection of specs/018 and installs it as in Story 1.
2. **Given** a computer that is not paired (no valid Client header or wrong certificate), **When** it asks the Host for updates, **Then** the Host refuses.
3. **Given** a Host that is off or unreachable, **When** a Client checks, **Then** the Client says the Host cannot be reached and keeps working on its current version.

---

### User Story 3 - The owner fills the releases folder by hand (Priority: P3)

An owner who does not want to give the app a GitHub token downloads a release's files themselves and copies them into the Host's releases folder, which the tray opens (Updates › Releases folder). The Host and its Clients then update from that folder exactly as in Stories 1 and 2.

**Why this priority**: a fallback; the token route is the everyday one.

**Independent Test**:
1. A Host with no token; copy the files of release N+1 into the folder opened by Updates › Releases folder.
2. Choose "Check for updates".
3. Expected: the Host finds N+1 and offers it as in Story 1.

**Acceptance Scenarios**:

1. **Given** no token, **When** the owner opens Updates in the tray, **Then** they see that updates come from GitHub when a token is set, or from files copied into the releases folder, and a menu item opens that folder.
2. **Given** a release's files copied into the folder, **When** the app checks, **Then** it is offered as in Story 1; files that are not part of a release are ignored.

---

### Edge Cases

- A job is running when the owner quits a Windows Host with an update ready: the existing safe-quit rule wins (the app does not stop running jobs); the update installs on the next quit that goes through.
- The download stops halfway (network, app quit): no half file is ever offered or installed; the next check starts over.
- A file in the releases folder does not match the size or checksum the release states: it is not offered, and the owner is told it is damaged.
- The releases folder holds several versions: only the newest is offered; older installers are removed after a newer one is complete, so the folder does not grow without end.
- GitHub limits or is down: the check fails quietly in the background (logged), loudly only when the owner asked by hand.
- A release has no installer for this system (for example only Windows): nothing is offered on the other system, without an error.
- The token is pasted with spaces or newlines: they are trimmed.
- The license of specs/017 is configured in a build: the license gate keeps working; updates no longer need it.
- A Client is on a newer version than the Host's folder (installed by hand): nothing is offered; versions never go down.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The Host app MUST let the owner enter, change and remove a GitHub token that can read the studio's release repository, during setup and later from the tray; the token MUST be stored only on the Host computer, readable only by the owner's account, never shown again in full, never sent anywhere but GitHub, and never given to Clients, the studio core, jobs or agents.
- **FR-002**: With a token, the Host MUST check GitHub for the repository's newest published release about 30 seconds after start and then every 4 hours, and when the owner chooses "Check for updates".
- **FR-003**: When the newest release is newer than the newest version already in the releases folder, the Host MUST download its installer files for every system it serves (Windows and macOS) and the files the updater needs to verify them into the releases folder, completing each file before it counts.
- **FR-004**: The Host MUST verify every downloaded or hand-copied installer against the size and checksum its release states before offering it; a file that fails MUST NOT be offered.
- **FR-005**: The Host MUST keep only the newest complete version in the releases folder, removing older installers after the newer one is verified, and MUST ignore files that are not part of a release.
- **FR-006**: The tray MUST have an Updates menu with "Check for updates", "Releases folder" (opens the folder) and the update token item (Host only), and say where updates come from; once a version is ready on Windows it MUST show "Restart to update (version)".
- **FR-007**: The Host app MUST update itself from its own releases folder; a Windows app MUST download the new version in the background and install it silently when the app quits through its normal (safe) quit or at once with "Restart to update", keeping the studio's data, settings and pairing.
- **FR-008**: A macOS app MUST NOT try to replace itself; it MUST tell the person a version is ready and open the installer on request, with the instruction to drag the app into Applications.
- **FR-009**: A paired Client MUST get versions only from its Host, through the pinned and authenticated connection of specs/018, and MUST need no token; the Host MUST refuse update requests that are not from a paired Client or from itself.
- **FR-010**: An app MUST offer only a version newer than the one it runs.
- **FR-011**: A failed check MUST leave the app working on its current version; background failures MUST be logged, and failures of a check the person asked for MUST be shown in plain words with what to do (for example: the token is wrong or expired; the token cannot read the repository; the Host cannot be reached).
- **FR-012**: *(removed 2026-12-07: the owner dropped the download page; new computers are installed by hand once.)*
- **FR-013**: Updates MUST work with no license configured; when a build has the license of specs/017, its gate MUST keep working unchanged, and updates MUST NOT require a lease.
- **FR-014**: The release workflow MUST publish, on each release, the files the Windows self-update needs alongside the installers, so a release made the usual way (tag `desktop-vX.Y.Z`) can be picked up with no hand step.
- **FR-015**: The user guide MUST explain, in Vietnamese, how to give the Host a token (which kind of token, which single permission, for which repository), how to update by hand through the releases folder, and how team computers update.

### Key Entities

- **Update token**: the owner's GitHub token, read-only access to the release repository; held by the Host app only; can be replaced or removed.
- **Releases folder**: a folder on the Host holding the newest version's installers and their verification files; filled from GitHub or by hand; the single source for the Host and its Clients.
- **Release**: one published version: number, installers per system, and per file a size and checksum.
- **Pending update**: on one computer, a downloaded and verified newer version waiting to install (Windows) or to be opened (macOS).

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: After a release is published, a running Windows Host with a token has it ready to install within 4 hours and 5 minutes with no action, and within 2 minutes of choosing "Check for updates" (on a normal home connection).
- **SC-002**: A Windows Host or Client goes from version N to N+1 with no clicks beyond quitting the app or choosing "Restart to update"; its films, styles, accounts, settings and pairing are all still there afterwards.
- **SC-003**: A paired Client updates from the Host without contacting GitHub and without any token on the Client (checked by the Client's network log in a test).
- **SC-004**: A damaged or partial installer is never offered (test: a file with one changed byte, a file cut short).
- **SC-005**: The token never appears in logs, in the studio's web pages or API, in jobs, or on Clients (test searches all of them after a full update cycle).
- **SC-006**: Setting up updates takes the owner under 5 minutes following the guide, from creating the token to the first successful check.
- **SC-007**: The release made after this feature ships (0.3.4 or later) reaches the owner's existing install through this route; the 0.3.3 install is the last one done by hand.

## Assumptions

- The studio's releases stay on the private GitHub repository `thanhthinhmai/claude-Utube` with tags `desktop-vX.Y.Z`, made by the existing release workflow; the token is a fine-grained personal access token with read-only "Contents" on that one repository, or a classic token with `repo` scope if the owner prefers.
- The owner's computer runs the Host; there is one Host per studio.
- Installers stay unsigned (as today): Windows shows its SmartScreen notice only on a first, manual install; macOS cannot replace an unsigned app by itself, so it stays "told and opened", as in neb-creative-tool.
- Integrity comes from HTTPS to GitHub, the pinned connection Host → Client, and the size and checksum in the release's own files; the Ed25519 signature of specs/017 is used only when a build has the license.
- Version 0.3.3, already installed by hand, cannot update itself (it has no token setting); it is installed over once more by hand with the first version that has this feature.
- No download page in the studio (owner's decision, 2026-12-07): a new computer gets its first installer from the owner (releases folder or GitHub).
- The license server code of specs/017 stays in the repository and keeps working for builds that configure it; this feature does not remove it.
