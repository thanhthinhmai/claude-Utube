# Spec: 091 Turn on license keys

The owner wants the desktop app to ask for a license key, as neb-creative-tool does. The code exists since specs/017 but no server, key pair or repo variable does. The server shares the VPS of neb-creative-tool, whose Caddy already holds ports 80 and 443.

## User story (P1)
As the owner, I start the license server on that VPS with one command, without breaking the other project, then hand out keys at `/admin`.

## Requirements
- FR-001 One command adds the license server beside a running Caddy; it opens no port of its own.
- FR-002 The other project's Caddyfile gets one marked block; it is restored when Caddy refuses it or the other site answers differently.
- FR-003 The signing key is made once on the VPS, never printed, never in the repo; running again keeps it.
- FR-004 Its service name differs from the other project's `license` service on the shared network.
- FR-005 Installers built afterwards ask for a key on a Host. Clients and `sh bin/studio app start` do not (unchanged).

## Success
- SC-001 `tests/license/run.sh` passes, with the script run against a fake docker (first run, second run, both ways back, refusals).
- SC-002 A real Caddy accepts neb's Caddyfile plus our block and routes both names.
- SC-003 On the VPS: `https://<domain>/health` answers and `https://creative.dailyneb.co` answers as before.
- SC-004 A new installer asks for a key on its first start and opens with a key made at `/admin`.
