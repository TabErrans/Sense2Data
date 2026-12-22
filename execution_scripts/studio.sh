#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
image=localhost/s2d-vision:cpu
suffix=_multi
open=1
for flag in "$@"; do
  case "$flag" in
    --multi) suffix=_multi ;;
    --no-open) open=0 ;;
    --help|-h) echo "Usage: ./execution_scripts/studio.sh [--multi] [--no-open]"; exit 0 ;;
    *) echo "Unknown flag: $flag" >&2; exit 2 ;;
  esac
done
target="output/studio/s2d_studio.html"
test -f "output/databases/poses$suffix.duckdb" || { echo "Missing output/databases/poses$suffix.duckdb" >&2; exit 1; }
podman image exists "$image" || ./execution_scripts/build.sh
mkdir -p output/studio
tmp=$(mktemp output/studio/.studio.XXXXXX)
trap 'rm -f "$tmp"' EXIT
sed '/^<!--DATA-->/,$d' pipeline/vision/studio.html > "$tmp"
if podman container exists s2d-batch; then
  podman exec -i s2d-batch python - "poses$suffix.duckdb" --snapshot < pipeline/vision/studio.py >> "$tmp"
else
podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id \
  -v "$PWD/output:/output:ro,Z" "$image" python - "poses$suffix.duckdb" < pipeline/vision/studio.py >> "$tmp"
fi
sed '1,/^<!--DATA-->/d' pipeline/vision/studio.html >> "$tmp"
mv -T "$tmp" "$target"
printf 'Open %s\n' "$PWD/$target"
if [ "$open" = 1 ]; then
  if command -v firefox >/dev/null 2>&1; then
    firefox --new-tab "$PWD/$target" &
  else
    echo "Firefox is unavailable. Open the path above in a browser." >&2
  fi
fi
