#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
exec podman build -q --layers -t localhost/s2d-vision:cpu \
    --build-context tracking=./pipeline/echo_pattern \
    --build-context transforms=./pipeline/transformations pipeline/vision
