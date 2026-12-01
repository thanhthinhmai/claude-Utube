#!/bin/sh
# Test of the Remotion engine (specs/044): film.json/timeline, stage, frame-exact fix, delivered copy untouched,
# engine refusals, uses, counter; one real build/render of the starter film when Remotion is installed.
#   sh tests/remotion/run.sh            (needs: python3, ffmpeg; node + sh bin/studio deps remotion for the real part)
# No network, no paid service.
set -eu
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd -P)
PY=python3
[ -x "$HERE/tools/.venv/bin/python" ] && PY="$HERE/tools/.venv/bin/python"
command -v ffmpeg >/dev/null 2>&1 || { echo "✗ cần ffmpeg"; exit 1; }
"$PY" -m unittest discover -s "$HERE/tests/remotion" -t "$HERE/tests/remotion" "$@"
