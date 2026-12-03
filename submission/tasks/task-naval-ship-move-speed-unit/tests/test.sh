#!/bin/sh
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec python "$here/verify.py" "${1:-$PWD}" --reward "${2:-/logs/verifier/reward.txt}"
