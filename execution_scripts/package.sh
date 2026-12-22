#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
for tool in node zenity ffmpeg; do
  command -v "$tool" >/dev/null || { echo "Missing $tool" >&2; exit 1; }
done
./execution_scripts/studio.sh --no-open "$@"
test ! -e output/studio/photos.s2d || { echo "Archive already exists. Back up and move photos.s2d and photos.json before rebuilding." >&2; exit 1; }
node pipeline/vision/package.mjs
./execution_scripts/studio.sh --no-open "$@"
