#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
  --test) set -- ;;
  '') set -- /output/poses_multi.duckdb ;;
  *) echo "Usage: ./experiments/compare.sh [--test]" >&2; exit 2 ;;
esac
if [ "$#" -gt 0 ]; then
  test -f output/poses_multi.duckdb || { echo "Run ./procesar.sh --multi first" >&2; exit 1; }
  set -- -v "$PWD/output:/output:ro,Z" localhost/s2d-vision:cpu python - "$@"
else
  set -- localhost/s2d-vision:cpu python -
fi
exec podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id "$@" < experiments/continuity.py
