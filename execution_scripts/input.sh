# SPDX-License-Identifier: MPL-2.0
# Sourced by process.sh so the batch and validator share the same mounts.
fail_input() { echo "$*" >&2; exit 2; }
[ "$#" -ge 2 ] && [ -n "$2" ] || fail_input "Expected --input FILE.mp4 or --input DIRECTORY"
case "$2" in
  /*) source_path=$2 ;;
  *) source_path=$caller/$2 ;;
esac
input=$(realpath -e -- "$source_path") || exit 2
shift 2
study=run-$(printf '%s' "$input" | sha256sum | cut -c1-12)
want_name=0
# Forward batch arguments in their original order.
for arg do
  shift
  if [ "$want_name" = 1 ]; then
    study=$arg
    want_name=0
    continue
  fi
  case "$arg" in
    --study) want_name=1 ;;
    --no-open) open=0 ;;
    --install|--background|--input|--video) fail_input "Cannot combine --input with $arg" ;;
    *) set -- "$@" "$arg" ;;
  esac
done
[ "$want_name" = 0 ] || fail_input "Expected a study name"
case "$study" in
  ''|[!a-zA-Z0-9]*|*[!a-zA-Z0-9_-]*) fail_input "Invalid study name. Start with a letter or digit and use letters, digits, - or _." ;;
esac
previous_umask=$(umask)
umask 077
output=$PWD/output/runs/$study
[ ! -L "$PWD/output/runs" ] && [ ! -L "$output" ] || fail_input "Study directories cannot be symbolic links"
mkdir -p output/runs
# A private staging directory keeps Podman's SELinux relabeling off user files.
hopper=$(mktemp -d "$PWD/output/runs/.input.XXXXXXXX")
trap 'rm -rf -- "$hopper"' EXIT
trap 'exit 1' HUP INT TERM
stage_mp4() {
  name=${1##*/}
  stem=${name%.*}
  case "$stem" in ''|.|..) fail_input "Invalid video name: $name" ;; esac
  [ ! -e "$hopper/$stem.mp4" ] || fail_input "Duplicate video stem: $stem"
  cp --reflink=auto -- "$1" "$hopper/$stem.mp4"
  found=1
}
found=0
if [ -d "$input" ]; then
  for file in "$input"/*.[mM][pP]4; do
    if [ -f "$file" ] && [ ! -L "$file" ]; then stage_mp4 "$file"; fi
  done
elif [ -f "$input" ]; then
  case "$input" in *.[mM][pP]4) stage_mp4 "$input" ;; esac
fi
[ "$found" = 1 ] || fail_input "No MP4 files found in $input"
if [ "${1:-}" != --check ]; then
  mkdir -p "$output"
  set -- --png "$@"
fi
umask "$previous_umask"
printf 'Study %s\n' "$output"
