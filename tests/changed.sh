#!/bin/sh
# Chạy đúng các bộ test của phần đã đổi so với main (specs/094).  sh tests/changed.sh [--list] [--only ui,harness]
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
exec python3 "$HERE/changed.py" "$@"
