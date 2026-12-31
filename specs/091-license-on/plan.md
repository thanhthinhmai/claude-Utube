# Plan: 091

Constitution: nothing in `lib/`, no new dependency, no secret in the repo.

- `deploy/license/install-shared.sh`, `compose.shared.yaml`, `site.caddy`: FR-001 to FR-004. The Caddyfile is written in place (`cat >`), because the container sees a bind-mounted file by its inode.
- `deploy/license/.env.example`: named by the README since specs/017 but ignored by `.env.*`, so it was never committed.
- `desktop/license-public-key.txt`, repo variable `LICENSE_SERVER_URL`, secret `LICENSE_SIGNING_KEY`: FR-005, no app code changes.
- Order: DNS, server, admin password, secret, public key in the repo, variable, then the release. The variable comes last: with it set and no public key, the release build stops.
