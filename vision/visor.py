"""Inspecciona los vídeos montados y genera un visor HTML local."""
import html
import sys
from pathlib import Path
from urllib.parse import quote

import cv2

root = Path("/hopper")
extensions = {".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v"}
hidden = set(sys.stdin.read().splitlines())
options = []
errors = []
for path in sorted(root.iterdir()):
    if path.name in hidden or path.is_symlink() or not path.is_file() or path.suffix.lower() not in extensions:
        continue
    cap = cv2.VideoCapture(str(path))
    try:
        fps = cap.get(cv2.CAP_PROP_FPS)
        expected = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
        count = 0
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            if count == 0:
                height, width = frame.shape[:2]
            count += 1
        if not count or (expected > 0 and count != expected):
            errors.append(f"{path.name} — {count} de {expected} fotogramas")
            continue
        info = f"{width} × {height} · {fps:.2f} fps · {count} fotogramas"
        print(path.name, info, file=sys.stderr)
        options.append(f'<option value="hopper/{quote(path.name)}" data-info="{info}">{html.escape(path.name)}</option>')
    finally:
        cap.release()

if errors:
    sys.exit("\n".join(errors))
if not options:
    sys.exit("No hay vídeos compatibles en hopper/.")

print("""<!doctype html>
<html lang="es"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Sense2Data · Visor</title>
<style>
body{background:#101820;color:#eee;font:1rem system-ui;max-width:1050px;margin:4vh auto;padding:0 4vw}
h1{font-size:1.45rem}span{color:#65dfbd}
select{font:inherit;padding:.6rem;max-width:100%;border-radius:.5rem}
video{display:block;width:100%;max-height:68vh;background:black;border-radius:.6rem}
</style>
<h1><span>Sense2Data</span> / Visor</h1>
<label>Hopper <select>""", *options, """</select></label>
<p aria-live="polite"></p>
<video controls playsinline preload="metadata"></video>
<script>
const menu=document.querySelector('select'), player=document.querySelector('video');
const info=document.querySelector('p');
function load(){
  info.textContent=menu.selectedOptions[0].dataset.info;
  player.src=menu.value;
}
menu.onchange=load;
player.onerror=()=>info.textContent+=' · El navegador no pudo reproducir este archivo.';
load();
</script></html>""")
