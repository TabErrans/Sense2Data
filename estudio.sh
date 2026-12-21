#!/bin/sh
set -eu
cd "$(dirname "$0")"
image=localhost/s2d-vision:cpu
suffix=
open=1
for flag in "$@"; do
  case "$flag" in
    --multi) suffix=_multi ;;
    --no-open) open=0 ;;
    --help|-h) echo "Uso: ./estudio.sh [--multi] [--no-open]"; exit 0 ;;
    *) echo "Opción desconocida: $flag" >&2; exit 2 ;;
  esac
done
target="output/estudio$suffix.html"
test -f "output/poses$suffix.duckdb" || { echo "Falta output/poses$suffix.duckdb" >&2; exit 1; }
podman image exists "$image" || podman build -q --layers -t "$image" vision
tmp=$(mktemp output/.estudio.XXXXXX)
trap 'rm -f "$tmp"' EXIT
sed '/^<!--DATOS-->/,$d' vision/estudio.html > "$tmp"
if podman container exists s2d-lote; then
  podman exec -i s2d-lote python - "poses$suffix.duckdb" --snapshot < vision/estudio.py >> "$tmp"
else
podman run --rm -i --network none --read-only --cap-drop=all --userns=keep-id \
  -v "$PWD/output:/output:ro,Z" "$image" python - "poses$suffix.duckdb" < vision/estudio.py >> "$tmp"
fi
sed '1,/^<!--DATOS-->/d' vision/estudio.html >> "$tmp"
mv -T "$tmp" "$target"
printf 'Abre %s\n' "$PWD/$target"
if [ "$open" = 1 ]; then
  if command -v firefox >/dev/null 2>&1; then
    firefox --new-tab "$PWD/$target" &
  else
    echo "Firefox no está instalado. Abre la ruta indicada arriba." >&2
  fi
fi
