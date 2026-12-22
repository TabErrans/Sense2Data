#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
image=localhost/s2d-vision:cpu
database=
open=1
while [ "$#" -gt 0 ]; do
  case "$1" in
    --multi) ;;
    --serve) . ./execution_scripts/node.sh; exec "$node_bin" pipeline/vision/serve.mjs ;;
    --database)
      [ "$#" -ge 2 ] || { echo "Expected a DuckDB file" >&2; exit 2; }
      shift
      database=$1 ;;
    --no-open) open=0 ;;
    --help|-h) echo "Usage: ./execution_scripts/studio.sh [--serve] [--database FILE.duckdb] [--no-open]"; exit 0 ;;
    *) echo "Unknown flag: $1" >&2; exit 2 ;;
  esac
  shift
done
mkdir -p output/databases
if [ -z "$database" ]; then
  if [ "$open" = 1 ] && command -v zenity >/dev/null && [ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]; then
    database=$(zenity --file-selection --title="S2D Studio · Open database" \
      --filename="$PWD/output/databases/" --file-filter="DuckDB | *.duckdb") || exit 0
  else
    database=output/databases/poses_multi.duckdb
  fi
fi
case "$database" in
  *.duckdb) ;;
  *) echo "Choose a .duckdb file" >&2; exit 2 ;;
esac
test -f "$database" || { echo "Missing database: $database" >&2; exit 1; }
database=$(realpath -- "$database")
output=$PWD/output
case "$database" in
  "$PWD"/output/runs/*/databases/poses_multi.duckdb) output=${database%/databases/poses_multi.duckdb} ;;
esac
target="$output/studio/s2d_studio.html"
podman image exists "$image" || ./execution_scripts/build.sh
mkdir -p "$output/studio"
tmp=$(mktemp "$output/studio/.studio.XXXXXX")
trap 'rm -f "$tmp"' EXIT
sed '/^<!--DATA-->/,$d' pipeline/vision/studio.html > "$tmp"
if [ "$database" = "$PWD/output/databases/poses_multi.duckdb" ] && podman container exists s2d-batch; then
  podman exec -i s2d-batch python - /output/databases/poses_multi.duckdb --snapshot < pipeline/vision/studio.py >> "$tmp"
else
  test ! -f "$database.wal" || { echo "Close the database before opening its snapshot." >&2; exit 1; }
  podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id:uid=1000,gid=1000 --user 1000:1000 \
    -v "$output:/output:ro,Z" -v "$database:/selected.duckdb:ro,Z" \
    "$image" python - /selected.duckdb < pipeline/vision/studio.py >> "$tmp"
fi
sed '1,/^<!--DATA-->/d' pipeline/vision/studio.html >> "$tmp"
mv -T "$tmp" "$target"
printf 'Open %s\n' "$target"
if [ "$open" = 1 ]; then
  if [ -f "$output/studio/photos.s2d" ]; then
    . ./execution_scripts/node.sh
    exec "$node_bin" pipeline/vision/serve.mjs
  else
    sh pipeline/vision/open_browser.sh "$target" &
  fi
fi
