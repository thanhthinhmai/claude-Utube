#!/bin/sh
# Test cho khung làm việc của agent: CLAUDE.md, hook, chọn bộ test (specs/094).  sh tests/harness/run.sh
set -eu
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")/../.." && pwd -P)
python3 -m unittest discover -s "$HERE/tests/harness" -t "$HERE/tests/harness" "$@"
