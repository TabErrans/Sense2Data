#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
./execution_scripts/build.sh
tmp=$(mktemp ./preview.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
privacy=output/pose_only.txt
[ -f "$privacy" ] || privacy=output/solo_pose.txt
[ -f "$privacy" ] || privacy=/dev/null
podman run -i --rm --network none --read-only --cap-drop=all --userns=keep-id:uid=1000,gid=1000 --user 1000:1000 \
    -v "$PWD/pipeline/hopper:/hopper:ro,Z" localhost/s2d-vision:cpu python preview.py < "$privacy" > "$tmp"
mv -T "$tmp" preview.html
printf 'Preview available at %s/preview.html\n' "$PWD"
