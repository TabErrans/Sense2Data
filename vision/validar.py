"""Comprobación de solo lectura contra vídeos y predicciones de referencia."""
import hashlib
from pathlib import Path

import av
import duckdb
import numpy as np


def require(condition, message):
    if not condition:
        raise ValueError(message)


def validate(db, paths, output, model=None):
    require(paths, "No hay vídeos")
    points, valid = db.execute("""
        SELECT count(*), count(*) FILTER (WHERE isfinite(x) AND isfinite(y)
            AND isfinite(confidence) AND isfinite(visibility) AND visibility BETWEEN 0 AND 1)
        FROM keypoints""").fetchone()
    require(points == valid == 133 * db.execute("SELECT count(*) FROM frames").fetchone()[0],
            "Faltan puntos o hay valores no válidos")
    names = db.execute("SELECT keypoint,keypoint_name FROM keypoint_dictionary ORDER BY keypoint").fetchall()
    links = db.execute("SELECT start_keypoint,end_keypoint FROM skeleton_links ORDER BY link_id").fetchall()
    require([i for i, _ in names] == list(range(133)), "Índices anatómicos incorrectos")
    require(len(links) == 65 and all(a != b and 0 <= a < 133 and 0 <= b < 133 for a, b in links),
            "Conexiones incorrectas")
    if model is not None:
        require(dict(names) == model.dataset_meta["keypoint_id2name"], "Nombres diferentes al modelo")
        require(links == [tuple(pair) for pair in model.dataset_meta["skeleton_links"]],
                "Conexiones diferentes al modelo")
    for path in paths:
        digest = hashlib.sha256()
        with path.open("rb") as src:
            for chunk in iter(lambda: src.read(1048576), b""):
                digest.update(chunk)
        sha = digest.hexdigest()
        rows = db.execute("""SELECT frame, seconds, width, height, sha256 FROM frames
                             WHERE video=? ORDER BY frame""", [path.name]).fetchall()
        require(rows, f"Falta {path.name}")
        samples = {0, len(rows)//2, len(rows)-1}
        with av.open(str(path)) as video:
            count = 0
            for i, frame in enumerate(video.decode(video=0)):
                label = f"{path.name} · frame {i}"
                require(i < len(rows) and rows[i] == (i, frame.time, frame.width, frame.height, sha), label)
                if model is not None and i in samples:
                    compare(db, model, path.name, i, frame.to_ndarray(format="bgr24"))
                count += 1
        require(count == len(rows), f"Recuento incorrecto en {path.name}")
        for folder in ("frames", "overlay"):
            directory = output / folder / path.stem
            if directory.exists():
                require(all((directory / f"{i:06}.png").is_file() for i in range(count)),
                        f"PNG incompletos en {directory}")
        print(f"{path.name} · {count} fotogramas comprobados", flush=True)
    print(f"DuckDB · {points} puntos completos")


def compare(db, model, video, frame, image):
    from mmpose.apis import inference_topdown
    prediction = inference_topdown(model, image)[0].pred_instances
    expected = np.column_stack((prediction.keypoints[0], prediction.keypoint_scores[0],
                                prediction.keypoints_visible[0]))
    stored = db.execute("""SELECT x,y,confidence,visibility FROM keypoints
                           WHERE video=? AND frame=? ORDER BY keypoint""", [video, frame]).fetchall()
    np.testing.assert_allclose(stored, expected, rtol=0, atol=1e-4, equal_nan=False,
                               err_msg=f"{video} · frame {frame}")


if __name__ == "__main__":
    import sys
    model = None
    if "--sample" in sys.argv:
        from lote import load_model, torch
        torch.set_num_threads(6)
        model = load_model()
    output = Path("/output")
    paths = sorted(p for p in Path("/hopper").iterdir()
                   if p.suffix.lower() == ".mp4" and not p.is_symlink() and p.is_file())
    with duckdb.connect(str(output / "poses.duckdb"), read_only=True) as db:
        validate(db, paths, output, model)
