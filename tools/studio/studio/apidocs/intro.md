REST API of claude-Utube studio: make films and learned styles as **jobs**, answer their **reviews**, read finished **films**, run **channels**, topics and lessons, and (owner) the settings behind them. The groups below follow the app's menu.

### Conventions
- **Base path**: every route lives under `/api/v1` on the studio's own address (the one in your browser, e.g. `http://127.0.0.1:<port>` for the desktop app). JSON in, JSON out, unless a route serves a file (video, picture, zip, subtitles).
- Answers are **not** wrapped in an envelope: each route returns its own object. Write routes often answer the changed object, or `204` with no body.
- In online mode each person sees **only their own** jobs, films, channels and styles. The owner sees everyone's in the owner routes.
- **Long work is a job**: making a film, a revision, learning a style, a fix, a redraw. The route answers at once with the job; poll `GET /api/v1/jobs/{job_id}` (every 10–30 s is plenty) or listen to `GET /api/v1/events`. Never hold one request open waiting for a film.
- A job's `status` is one of `queued`, `running`, `waiting_review`, `waiting_resume`, `done`, `failed`, `stopped`. `waiting_review` means a person must answer: read it with `GET /api/v1/reviews/{rid}` and answer with `POST /api/v1/reviews/{rid}/decision`.
- Calls marked **[Paid]** use a film or learn credit of the account. Calls whose description says *Starts Claude work* use the studio's Claude plan time but no credit: still ask the user first.

### Errors
- Every error is `{"error": {"code": "<machine code>", "message": "<text for a person>"}}` with a 4xx/5xx status. Branch on `code`; show `message` as is (it may be Vietnamese).
- Common codes: `auth_required` (401), `bad_token` (401), `forbidden` / `token_forbidden` / `spend_not_allowed` (403), `not_found` (404), `idempotency_conflict` (409), `invalid` (422, also for a body that does not match the model), `too_large` (413), `rate_limit` (429, with `Retry-After`), `license_locked` (423, desktop app license).

### Authentication
- **API token** (`token`): `Authorization: Bearer fs_…`, made on **Your account › API tokens** (the owner sees everyone's under Settings › API tokens). Click **Authorize** above and paste it to try calls; it is kept across reloads. A token acts as the person who made it, never with more than their current role. It is shown once; only its hash is stored.
- Each token has rules checked before the route runs: requests a minute (**429** + `Retry-After`), an expiry, and *may spend* for **[Paid]** calls (**403** `spend_not_allowed` without it). Every token request is logged (method, path, outcome; never the content) for 30 days.
- **Paths a token can never use** (**403** `token_forbidden`, and left out of this reference): making or listing tokens (`/me/tokens`, `/admin/tokens`), user admin (`/admin/users`, `/admin/accounts`), Claude accounts (`/admin/claude`), and changing or deleting your own account (`PUT /me`, `DELETE /me`). Use the app in a browser for those.
- **Session cookie** (`session`): `studio_session`, set by `POST /api/v1/auth/login`. The browser sends it by itself, so "Try it out" works once you are signed in. Write calls from a browser session must also send the header `X-Studio: 1` (CSRF guard); a token does not need it.
- **Roles**: `admin` (the studio owner) and `customer` (a member). Owner routes answer **403** to a member.
- **Public**, no sign-in: `/api/v1/health`, `/api/v1/auth/*`, and the one-time links `/api/v1/uploads/t/*` and `/api/v1/films/t/*` (the link is the key).

### Uploads and downloads
- To give the studio a video (for learning a style), ask for a one-time link with `POST /api/v1/uploads/tickets` (name and size), then `PUT` the raw file to the returned URL within 30 minutes. Pass the upload ids to the learn job.
- To take a finished film out, `POST /api/v1/films/{name}/tickets` returns a one-time download link (30 minutes) usable with plain `curl`, no token.

### Idempotency
- Send an `Idempotency-Key` header (any unique text ≤ 100 characters) on `POST /api/v1/jobs`. Retrying with the same key and body returns the first job instead of starting a second one, for 24 hours; the same key with a different body answers **409** `idempotency_conflict`.

### For agents
- **MCP**: `POST /api/mcp` is an MCP server (Streamable HTTP) with tools for the main flows (`list_styles`, `make_film`, `revise_film`, `learn_style`, `start_upload`, `list_jobs`, `get_job`, `get_review`, `answer_review`, `film_steps`, `film_download_url`) plus `list_operations`, `describe_operation` and `api_request` for everything in this reference. Same token, same rules. Claude Code: `claude mcp add --transport http film-studio <origin>/api/mcp --header "Authorization: Bearer fs_…"`.
- This reference as JSON: `GET /api/v1/openapi.json` with the token. Read it first, then work.
- Good manners: ask the user before every **[Paid]** call and every *Starts Claude work* call; send an `Idempotency-Key` when making a job; poll jobs instead of waiting; when a job is `waiting_review`, show the review to the user and send their answer, do not decide for them.
- Desktop app: the API is on `127.0.0.1` only. An agent on another computer needs the studio's real address over HTTPS (online mode).
