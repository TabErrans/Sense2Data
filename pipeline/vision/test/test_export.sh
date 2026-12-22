#!/bin/sh
set -eu
cd "$(dirname "$0")/../../.."
./execution_scripts/build.sh
exec podman run --rm --network none --read-only --cap-drop=all localhost/s2d-vision:cpu
