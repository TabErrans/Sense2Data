#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for tool in node zenity ffmpeg; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
./execution_scripts/studio.sh --no-open "$@"
exec node pipeline/vision/package.mjs
