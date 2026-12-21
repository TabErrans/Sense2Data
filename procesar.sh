#!/bin/sh
set -eu
cd "$(dirname "$0")"
image=localhost/s2d-vision:cpu
case "${1:-}" in
  --help|-h)
    cat <<'HELP'
Uso: ./procesar.sh [--background] [--multi] [--max-people N] [--overlay] [--png] [--threads N] [--limit N] [--video NOMBRE.mp4 ...]
Sin opciones procesa todos los MP4 en DuckDB. Reanuda automáticamente.
--install      Preparar imagen y pesos sin ejecutar inferencia. Admite --multi.
--max-people N Máximo opcional por fotograma. 0 conserva todas las detecciones.
--multi        Detectar personas y seguirlas en output/poses_multi.duckdb.
--threshold N  Umbral de persona para --multi (0.60 por defecto).
--background   Ejecutar en segundo plano (primera opción).
--overlay      Guardar imágenes con el esqueleto en output/overlay/.
--png          Guardar también los fotogramas originales.
--threads N    Hilos de PyTorch (6 por defecto).
--limit N      Primeros N fotogramas por vídeo (0 para todos).
--video FILE   Nombre exacto en hopper/. Repetible.
--test         Probar el generador con datos sintéticos, sin vídeos personales.
--status       Consultar progreso mientras se ejecuta.
--check        Verificar la base tras finalizar el lote completo.
--check --sample  Comparar también tres fotogramas por vídeo con RTMPose-X.
HELP
    exit 0 ;;
  --test)
    podman build -q --layers -t "$image" vision
    exec podman run --rm --network none --read-only --cap-drop=all "$image" python -m unittest -v test_generador test_multi ;;
  --status) exec podman logs --tail 8 s2d-lote ;;
esac
if podman container exists s2d-lote; then
  echo 'Ya existe un lote. Consulta ./procesar.sh --status' >&2
  exit 1
fi
if [ "${1:-}" = --check ]; then
  shift
  podman build -q --layers -t "$image" vision
  exec podman run --rm --network none --read-only --cap-drop=all --userns=keep-id \
    -v s2d-x-test:/models:ro -v "$PWD/output:/output:ro,Z" -v "$PWD/hopper:/hopper:ro,Z" \
    "$image" python validar.py "$@"
fi
if [ "${1:-}" = --install ]; then
  case "$*" in
    --install|"--install --multi") ;;
    *) echo "Uso: ./procesar.sh --install [--multi]" >&2; exit 2 ;;
  esac
fi
mode=--rm
if [ "${1:-}" = "--background" ]; then
  shift
  mode="-d --rm"
fi
mkdir -p output
podman build -q --layers -t "$image" vision
if ! podman run --rm --network none -v s2d-x-test:/models:ro "$image" test -s /models/x; then
  podman run --rm --read-only --cap-drop=all -v s2d-x-test:/models "$image" python -c '
from pathlib import Path
from urllib.request import urlopen
import hashlib
url = "https://download.openmmlab.com/mmpose/v1/projects/rtmposev1/rtmpose-x_simcc-coco-wholebody_pt-body7_270e-384x288-401dfc90_20230629.pth"
data = urlopen(url, timeout=120).read()
if hashlib.sha256(data).hexdigest() != "401dfc904a12d2cbb44ba83c17cd2a45399fead4e29b6fd73137724cadc03419":
    raise ValueError("SHA-256 incorrecto")
Path("/models/x.tmp").write_bytes(data)
Path("/models/x.tmp").replace("/models/x")
'
fi
for option in "$@"; do
  if [ "$option" = "--multi" ]; then
    if ! podman run --rm --network none -v s2d-detector:/detector:ro "$image" test -s /detector/person.pth; then
      podman run --rm --read-only --cap-drop=all -v s2d-detector:/detector "$image" python -c '
from torch.hub import download_url_to_file
from multi import DETECTOR_SHA
download_url_to_file("https://download.pytorch.org/models/fasterrcnn_mobilenet_v3_large_320_fpn-907ea3f9.pth",
                     "/detector/person.pth", hash_prefix=DETECTOR_SHA)'
    fi
    break
  fi
done
if [ "${1:-}" = --install ]; then
  echo "Entorno Podman y pesos preparados."
  exit 0
fi
exec podman run $mode --name s2d-lote --network none --read-only --cap-drop=all --security-opt=no-new-privileges \
  --userns=keep-id -v s2d-detector:/detector:ro -v s2d-x-test:/models:ro -v "$PWD/hopper:/hopper:ro,Z" \
  -v "$PWD/output:/output:Z" "$image" python -u lote.py "$@"
