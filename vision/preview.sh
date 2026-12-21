#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
podman build --layers -t localhost/s2d-vision:cpu vision
tmp=$(mktemp ./preview.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
privacy=output/pose_only.txt
[ -f "$privacy" ] || privacy=output/solo_pose.txt
[ -f "$privacy" ] || privacy=/dev/null
podman run -i --rm --network none --read-only --cap-drop=all --userns=keep-id \
    -v "$PWD/hopper:/hopper:ro,Z" localhost/s2d-vision:cpu python preview.py < "$privacy" > "$tmp"
mv -T "$tmp" preview.html
printf 'Preview available at %s/preview.html\n' "$PWD"
