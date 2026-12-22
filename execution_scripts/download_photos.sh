#!/usr/bin/env bash
# SPDX-License-Identifier: MPL-2.0
set -euo pipefail
umask 077
root=$(cd "$(dirname "$0")/.." && pwd)
manifest="$root/execution_scripts/photos.sha256"
out="$root/output/studio"
source_dir=
case "$#:${1:-}" in
  0:) ;;
  2:--from-dir) source_dir=$(realpath -e -- "$2") ;;
  *) echo "Usage: $0 [--from-dir DIRECTORY]" >&2; exit 2 ;;
esac
mkdir -p "$out"
if [[ -e "$out/photos.s2d" ]]; then
  cd "$out"
  tail -n 1 "$manifest" | sha256sum --check -
  exit
fi
tmp=$(mktemp -d "$out/.download.XXXXXXXX")
trap 'rm -rf -- "$tmp"' EXIT
cd "$tmp"
parts=(photos.s2d.part00 photos.s2d.part01)
if [[ -n "$source_dir" ]]; then
  for part in "${parts[@]}"; do ln -s "$source_dir/$part" "$part"; done
else
  gh release download study-v1 --repo TabErrans/Sense2Data \
    --pattern "${parts[0]}" --pattern "${parts[1]}"
fi
head -n 2 "$manifest" | sha256sum --check -
cat "${parts[@]}" > photos.s2d
tail -n 1 "$manifest" | sha256sum --check -
ln -T photos.s2d "$out/photos.s2d"
echo "Verified archive ready. Start Studio and choose Unlock photos."
