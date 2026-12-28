#!/bin/bash
# Starts DECODE on macOS with a public link. Ctrl+C stops it. Options go to src/server/open.js:
#   scripts/macos/run.sh            the Developer can be anywhere
#   scripts/macos/run.sh --local    both computers in the same Wi-Fi
set -euo pipefail
cd "$(dirname "$0")/../.."

if [ ! -d app/mirotalk/node_modules ] || [ ! -f app/mirotalk/app/src/config.js ] || [ ! -d src/analysis/.venv ]; then
    echo "Run scripts/macos/setup.sh first." >&2
    exit 1
fi
# caffeinate: a sleeping Mac would end the meeting or the analysis.
exec caffeinate -i node src/server/open.js "$@"
