#!/bin/sh
set -eu
cd "$(dirname "$0")/.."
image=localhost/s2d-vision:cpu
case "${1:-}" in
  --help|-h)
    cat <<'HELP'
Usage: ./execution_scripts/process.sh [--background] [--multi] [--video FILE ...] [flags]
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
if [ "${1:-}" = --check ]; then
  shift
  ./execution_scripts/build.sh
  exec podman run --rm --network none --read-only --cap-drop=all --userns=keep-id \
    -v s2d-detector:/detector:ro -v s2d-x-test:/models:ro -v "$PWD/output:/output:ro,Z" -v "$PWD/pipeline/hopper:/hopper:ro,Z" \
    "$image" python validate.py --multi "$@"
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
mkdir -p output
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
exec podman run $mode --name s2d-batch --network none --read-only --cap-drop=all --security-opt=no-new-privileges \
  --userns=keep-id -v s2d-detector:/detector:ro -v s2d-x-test:/models:ro -v "$PWD/pipeline/hopper:/hopper:ro,Z" \
  -v "$PWD/output:/output:Z" "$image" python -u batch.py --multi "$@"
