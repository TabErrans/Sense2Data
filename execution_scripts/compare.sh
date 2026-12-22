#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
case "${1:-}" in
  --test) set -- ;;
  '') set -- /output/databases/poses_multi.duckdb ;;
  *) echo "Usage: ./execution_scripts/compare.sh [--test]" >&2; exit 2 ;;
esac
if [ "$#" -gt 0 ]; then
  test -f output/databases/poses_multi.duckdb || { echo "Run ./execution_scripts/process.sh first" >&2; exit 1; }
  set -- -v "$PWD/output:/output:ro,Z" localhost/s2d-vision:cpu python - "$@"
else
  set -- localhost/s2d-vision:cpu python -
fi
exec podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id:uid=1000,gid=1000 --user 1000:1000 "$@" < pipeline/vision/test/continuity.py
