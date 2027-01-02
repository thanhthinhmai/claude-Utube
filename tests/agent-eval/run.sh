#!/bin/sh
# Đo agent bằng 8 tình huống (specs/096). TỐN LƯỢT CLAUDE: mỗi tình huống một lượt. Không nằm trong các bộ test thường ngày.
#   sh tests/agent-eval/run.sh [--only 3,5] [--repeat N] [--model M] [--repo <cây làm việc khác>]
HERE=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
exec python3 "$HERE/run.py" "$@"
