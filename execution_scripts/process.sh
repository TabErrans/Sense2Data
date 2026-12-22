#!/bin/sh
set -eu
caller=$PWD
cd "$(dirname "$0")/.."
image=localhost/s2d-vision:cpu
case "${1:-}" in
  --help|-h)
    cat <<'HELP'
Usage: ./execution_scripts/process.sh [--background] [--multi] [--video FILE ...] [flags]
       ./execution_scripts/process.sh --input FILE_OR_DIRECTORY [--study NAME] [--no-open] [flags]
--input PATH    Process an MP4 or directory into a local DuckDB, PNG frames and Studio.
--study NAME    Add to a named study under output/runs/ (default per input path).
--no-open       Generate Studio without opening the browser.
Process all MP4s in pipeline/hopper/ by default. Resume completed frames automatically.
--install       Prepare the image and model weights.
--multi         Detect and track people (default in process.sh).
--threshold N   Minimum detection score (default 0.60).
--max-people N  Cap detections per frame (0 keeps all).
--min-track-frames N  Keep tracks observed in at least N frames per video (default 5, 1 disables duration filtering).
--background    Run detached. Put this flag first.
--overlay       Save annotated PNGs.
--png           Save clean frames for Studio.
--threads N     PyTorch threads (default 6).
--limit N       First N frames per video (0 for all).
--video FILE    Exact filename in pipeline/hopper/. Repeat to select more files.
--test          Run synthetic tests.
--status        Show progress.
--check         Validate the completed batch.
--check --sample  Repeat inference on three frames per video.
HELP
    exit 0 ;;
  --test)
    ./execution_scripts/build.sh
    exec podman run --rm --network none --read-only --cap-drop=all "$image" python -m unittest -v test_generator test_multi ;;
  --status) exec podman logs --tail 8 s2d-batch ;;
esac
if podman container exists s2d-batch; then
  echo 'A batch is running. Use ./execution_scripts/process.sh --status' >&2
  exit 1
fi
hopper=$PWD/pipeline/hopper
output=$PWD/output
open=1
if [ "${1:-}" = --input ]; then
  . ./execution_scripts/input.sh
fi
if [ "${1:-}" = --check ]; then
  shift
  ./execution_scripts/build.sh
  podman run --rm --network none --read-only --cap-drop=all --userns=keep-id:uid=1000,gid=1000 --user 1000:1000 \
    -v s2d-detector:/detector:ro -v s2d-x-test:/models:ro -v "$output:/output:ro,Z" -v "$hopper:/hopper:ro,Z" \
    "$image" python validate.py --multi "$@"
  exit 0
fi
if [ "${1:-}" = --install ]; then
  case "$*" in
    --install|"--install --multi") ;;
    *) echo "Usage: ./execution_scripts/process.sh --install [--multi]" >&2; exit 2 ;;
  esac
fi
mode=--rm
if [ "${1:-}" = "--background" ]; then
  shift
  mode="-d --rm"
fi
mkdir -p "$output"
./execution_scripts/build.sh
if ! podman run --rm --network none -v s2d-x-test:/models:ro "$image" test -s /models/x; then
  podman run --rm --read-only --cap-drop=all -v s2d-x-test:/models "$image" python -c '
from pathlib import Path
from urllib.request import urlopen
import hashlib
url = "https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/rtmpose-x_simcc-coco-wholebody_pt-body7_270e-384x288-401dfc90_20230629.pth"
data = urlopen(url, timeout=120).read()
if hashlib.sha256(data).hexdigest() != "401dfc904a12d2cbb44ba83c17cd2a45399fead4e29b6fd73137724cadc03419":
    raise ValueError("SHA-256 mismatch")
Path("/models/x.tmp").write_bytes(data)
Path("/models/x.tmp").replace("/models/x")
'
fi
if ! podman run --rm --network none -v s2d-detector:/detector:ro "$image" test -s /detector/person.pth; then
  podman run --rm --read-only --cap-drop=all -v s2d-detector:/detector "$image" python -c '
from torch.hub import download_url_to_file
from multi import DETECTOR_SHA
download_url_to_file("https://download.pytorch.org/models/fasterrcnn_mobilenet_v3_large_320_fpn-907ea3f9.pth",
                     "/detector/person.pth", hash_prefix=DETECTOR_SHA)'
fi
if [ "${1:-}" = --install ]; then
  echo "Podman image and model weights ready."
  exit 0
fi
podman run $mode --name s2d-batch --network none --read-only --cap-drop=all --security-opt=no-new-privileges \
  --userns=keep-id:uid=1000,gid=1000 --user 1000:1000 -v s2d-detector:/detector:ro -v s2d-x-test:/models:ro -v "$hopper:/hopper:ro,Z" \
  -v "$output:/output:Z" "$image" python -u batch.py --multi "$@"
if [ "$output" != "$PWD/output" ]; then
  database=$output/databases/poses_multi.duckdb
  printf 'Database %s\n' "$database"
  set -- --database "$database"
  if [ "$open" = 0 ]; then set -- "$@" --no-open; fi
  ./execution_scripts/studio.sh "$@"
fi
