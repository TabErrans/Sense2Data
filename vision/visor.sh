#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
podman build --layers -t localhost/s2d-vision:cpu vision
tmp=$(mktemp ./visor.XXXXXXXX)
trap 'rm -f "$tmp"' EXIT
privacy=output/solo_pose.txt
[ -f "$privacy" ] || privacy=/dev/null
podman run -i --rm --network none --read-only --cap-drop=all --userns=keep-id \
    -v "$PWD/hopper:/hopper:ro,Z" localhost/s2d-vision:cpu python visor.py < "$privacy" > "$tmp"
mv -T "$tmp" visor.html
printf 'Visor disponible en %s/visor.html\n' "$PWD"
