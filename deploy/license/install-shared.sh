#!/bin/sh
# The license server on a VPS where another project's Caddy already holds ports 80 and 443 (specs/091).
#   sh deploy/license/install-shared.sh license.example.com owner/repo
# Safe to run again: the signing key is made once and kept. The other project's Caddyfile gets one marked block; the
# file from before is kept beside .env, and is put back when Caddy refuses the new one or the other site changes.
set -eu
umask 077
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
ROOT=$(CDPATH='' cd -- "$HERE/../.." && pwd -P)
DOMAIN=${1:-} REPO=${2:-}
ENV=$HERE/.env
IMAGE=claude-utube-license:latest
IN=/etc/caddy/Caddyfile
BEGIN="# >>> claude-utube license server" END="# <<< claude-utube license server"
die() { echo "XX  $*" >&2; exit 1; }
SUDO=""; [ "$(id -u)" -eq 0 ] || SUDO=sudo
d() { $SUDO docker "$@"; }
val() { sed -n "s/^$1=//p" "$ENV" 2>/dev/null | head -1; }
code() { curl -s -o /dev/null -m 15 -w '%{http_code}' "https://$1/" || true; }

[ -n "$DOMAIN" ] || DOMAIN=$(val DOMAIN)
[ -n "$REPO" ] || REPO=$(val GITHUB_REPO)
printf '%s' "$DOMAIN" | grep -Eq '^[a-z0-9-]+(\.[a-z0-9-]+)+$' || die "usage: sh install-shared.sh license.example.com owner/repo"
printf '%s' "$REPO" | grep -Eq '^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$' || die "usage: sh install-shared.sh license.example.com owner/repo"
command -v docker >/dev/null 2>&1 || die "Docker is not on this server"

# 1. the Caddy that is already here
CADDY=$(d ps --filter publish=443 --format '{{.ID}}')
[ -n "$CADDY" ] || die "no container holds port 443 here: use compose.yaml (README, section 3)"
[ "$(printf '%s\n' "$CADDY" | wc -l)" -eq 1 ] || die "more than one container holds port 443"
d exec "$CADDY" caddy version >/dev/null 2>&1 || die "the container on port 443 is not Caddy"
FILE=$(d inspect -f '{{range .Mounts}}{{if eq .Destination "/etc/caddy/Caddyfile"}}{{.Source}}{{end}}{{end}}' "$CADDY")
[ -n "$FILE" ] && $SUDO test -f "$FILE" || die "that Caddy has no Caddyfile mounted at $IN"
NET=$(d inspect -f '{{range $k, $v := .NetworkSettings.Networks}}{{println $k}}{{end}}' "$CADDY" | sed '/^$/d' | head -1)
[ -n "$NET" ] || die "that Caddy is on no Docker network"
OTHER=$(d exec "$CADDY" printenv DOMAIN 2>/dev/null || true)
[ "$OTHER" != "$DOMAIN" ] || die "$DOMAIN is already the other project's address: choose another one"
echo "OK  Caddy found: network $NET, Caddyfile $FILE"

# 2. the image, then the key (made once) and .env
d build -q -f "$HERE/license.Dockerfile" -t "$IMAGE" "$ROOT" >/dev/null
echo "OK  image built"
KEY=$(val LICENSE_SIGNING_KEY) PUB=$(val LICENSE_PUBLIC_KEY) TOKEN=$(val GITHUB_TOKEN)
if [ -z "$KEY" ]; then
  T=$(mktemp -d)
  trap 'rm -rf "$T"' EXIT
  PUB=$(d run --rm --network none -u "$(id -u):$(id -g)" -v "$T:/out" "$IMAGE" python cli.py keygen --out /out/key 2>/dev/null)
  KEY=$(cat "$T/key")
  rm -rf "$T"
  [ -n "$KEY" ] && [ -n "$PUB" ] || die "no signing key was made"
  echo "OK  signing key made, kept in $ENV"
fi
printf '%s=%s\n' DOMAIN "$DOMAIN" LICENSE_SIGNING_KEY "$KEY" LICENSE_PUBLIC_KEY "$PUB" GITHUB_REPO "$REPO" \
  GITHUB_TOKEN "$TOKEN" EDGE_NETWORK "$NET" > "$ENV.new"
mv "$ENV.new" "$ENV"

# 3. the server
mkdir -p "$HERE/data"
$SUDO chown 1000:1000 "$HERE/data"
d compose -f "$HERE/compose.shared.yaml" --env-file "$ENV" up -d
i=0
until d exec "$CADDY" wget -q -O /dev/null http://cu-license:8899/health 2>/dev/null; do
  i=$((i + 1)); [ "$i" -le 30 ] || die "the license server does not answer: docker logs claude-utube-license-cu-license-1"
  sleep "${CU_WAIT_S:-2}"
done
echo "OK  license server up"

# 4. one block in the other Caddyfile. Written with `cat >`: the container sees the file by its inode
BEFORE=$([ -z "$OTHER" ] || code "$OTHER")
BACKUP=$HERE/Caddyfile.before
$SUDO cat "$FILE" > "$BACKUP"
put() { $SUDO sh -c 'cat > "$1"' sh "$FILE" < "$1"; }
back() {
  put "$BACKUP"
  d exec "$CADDY" caddy reload --config "$IN" --adapter caddyfile >/dev/null 2>&1 || true
  die "$1. The Caddyfile from before is back in place"
}
{
  awk -v b="$BEGIN" -v e="$END" '$0 == b { skip = 1 } !skip { print } $0 == e { skip = 0 }' "$BACKUP"
  echo "$BEGIN"; sed "s/__DOMAIN__/$DOMAIN/" "$HERE/site.caddy"; echo "$END"
} > "$HERE/Caddyfile.new"
put "$HERE/Caddyfile.new"
rm -f "$HERE/Caddyfile.new"
d exec "$CADDY" cat "$IN" | grep -qF "$BEGIN" || back "Caddy does not see the changed file"
d exec "$CADDY" caddy validate --config "$IN" --adapter caddyfile >/dev/null 2>&1 || back "Caddy refuses the new Caddyfile"
d exec "$CADDY" caddy reload --config "$IN" --adapter caddyfile >/dev/null 2>&1 || back "Caddy did not load the new Caddyfile"
if [ -n "$OTHER" ]; then
  AFTER=$(code "$OTHER")
  [ "$BEFORE" = "$AFTER" ] || back "https://$OTHER answered $BEFORE before and $AFTER after"
  echo "OK  https://$OTHER answers as before ($AFTER)"
fi

# 5. from outside (the first certificate takes a moment)
i=0
until curl -fsS -m 10 "https://$DOMAIN/health" >/dev/null 2>&1; do
  i=$((i + 1))
  if [ "$i" -gt 15 ]; then
    echo "!!  https://$DOMAIN/health does not answer yet: check that its A record points at this server, wait a few minutes, run this again"
    break
  fi
  sleep "${CU_WAIT_S:-4}"
done
[ "$i" -gt 15 ] || echo "OK  https://$DOMAIN answers"
echo
echo "Public key (not secret; goes into desktop/license-public-key.txt):"
echo "$PUB"
