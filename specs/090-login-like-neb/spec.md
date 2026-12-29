# Feature Specification: signing in works the way it does in neb-creative-tool

**Created**: 2026-12-29 · **Status**: Implemented, waits for the owner's look · **Level**: Light (Nhẹ)

**Input**: The owner: "trace lại code phần login, forgot your password có hoạt động không vậy?", then "trace kỹ code luồng làm đăng nhập cho tao rồi làm theo dự án creative tool cho tao".

## Why

"Forgot your password?" says a link is on its way, but the studio on one machine sends no mail: the link lands in a file nobody looks at. neb-creative-tool has no such page: an owner sets a new password for people. The studio took that over in specs/008 but kept the old page, and its sign-in still differs from neb's in smaller ways.

| | neb-creative-tool | the studio before |
|---|---|---|
| Forgotten password | the owner sets a new one in Settings → Users | a page that promises a mail |
| Failed sign-ins | only failures count, 5 in 15 minutes; a good sign-in clears them; the page says how long to wait | every try counts, good ones too (10 in 15 minutes); no time given |
| Changing your own password | typed twice; other browsers signed out, this one stays | typed once; other browsers stay signed in |
| Owner resets own password, "sign out everywhere" on oneself | this browser stays | this browser is signed out too |
| New password for someone | a window in the page, password hidden | the browser's own prompt, password in plain sight |
| Session | 30 days, renewed while used | ends 30 days after signing in, used or not |
| After signing in | back to the page asked for | always the first page |
| Role changed | signed out, signs in again | stays signed in |
| Sign-in page while signed in | leads into the app | shows the form again |
| Signing out | the next person starts on the first page | starts on the page that was open |
| A member on an owner page | says whose page it is, with a way back | one red line |
| Weak password | under 10 characters, or one character repeated | under 10 characters |

## User story (P1)

Someone who cannot sign in is told what really works; someone who can sign in gets neb's behaviour.

1. **Given** the sign-in page, **then** it names the owner as the one who sets a new password, and no page or address offers a mailed link.
2. **Given** an owner who forgot their own password, **when** they run one command on the studio's computer, **then** they sign in with the new password.

## Requirements

- **FR-001** No reset by mail: the page, its addresses and its mail are gone. Old bookmarks lead to the sign-in page.
- **FR-002** Only failed sign-ins count: 5 for one email or for one address in 15 minutes. A good sign-in clears the email's failures. The refusal says how many minutes are left.
- **FR-003** A session lasts 30 days from its last use.
- **FR-004** Changing one's own password asks for the new one twice, signs out the other browsers and keeps this one.
- **FR-005** An owner who resets their own password or signs themselves out everywhere in Settings → Users keeps this browser.
- **FR-006** Settings → Users asks for a new password in a window of the page, with the password hidden.
- **FR-007** Signing in leads back to the page that was asked for, only ever inside the studio.
- **FR-008** A password of one repeated character is refused.
- **FR-009** A command on the studio's computer sets a new password for the owner (or a named person), ends their sessions and clears their failed sign-ins. neb has no such way back; a studio with one owner needs it once the mailed link is gone. A job's agent cannot run it.
- **FR-010** Someone whose role changes signs in again.
- **FR-011** The sign-in page leads someone already signed in into the studio.
- **FR-012** After signing out, the page that was open is forgotten.
- **FR-013** A member who opens an owner page reads that it is the owner's and gets a way back; someone turned off reads that, once their password is right.

## Kept different from neb, on purpose

- People sign in with an **email**, not a user name: accounts, films and notices hang on it.

## Success criteria

- **SC-001** 0 places in the app offer a link by mail; the two old addresses take no requests.
- **SC-002** 11 good sign-ins in a row are all accepted; after 5 bad ones the 6th try is refused with the minutes left.
- **SC-003** After a password change, this browser still works and a second one is signed out.
- **SC-004** With the command, an owner locked out by failures signs in at the first try.
