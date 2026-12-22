#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
podman build --layers -t localhost/s2d-vision:cpu .
exec podman run --rm --network none --read-only --cap-drop=all localhost/s2d-vision:cpu
