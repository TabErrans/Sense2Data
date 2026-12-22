import argparse
import hashlib
import io
import pickle
import time
import types
from pathlib import Path

from drawing import overlay, write_png

import av
import cv2
import duckdb
import mmpose
import numpy as np
import torch
from mmpose.apis import init_model, inference_topdown

SHA = "401dfc904a12d2cbb44ba83c17cd2a45399fead4e29b6fd73137724cadc03419"
CONFIG = ("wholebody_2d_keypoint/rtmpose/coco-wholebody/"
          "rtmpose-x_8xb32-270e_coco-wholebody-384x288.py")
OUT = Path("/output")


class Skip:
    """Ignore NumPy training metadata."""
    def __init__(self, *args):
        pass

    def __setstate__(self, state):
        pass


class Restricted(pickle.Unpickler):
    def find_class(self, module, name):
        if (module, name) in {("numpy", "dtype"), ("numpy", "ndarray"),
                             ("numpy.core.multiarray", "_reconstruct"), ("_codecs", "encode")}:
            return Skip
        if (module, name) in {("collections", "OrderedDict"), ("torch._utils", "_rebuild_tensor_v2"),
                             ("torch", "FloatStorage"), ("torch", "LongStorage")}:
            return super().find_class(module, name)
        raise ValueError(module, name)


def load_model():
    data = Path("/models/x").read_bytes()
    # The test volume includes an eight-byte length field.
    if len(data) == 227232567:
        data = data[8:]
    if hashlib.sha256(data).hexdigest() != SHA:
        raise ValueError("RTMPose-X SHA-256 mismatch")
    loader = types.SimpleNamespace(__name__="restricted", Unpickler=Restricted,
                                   load=lambda f, **kw: Restricted(f, **kw).load())
    model = init_model(str(Path(mmpose.__file__).parent / ".mim/configs" / CONFIG), None, device="cpu")
    model.load_state_dict(torch.load(io.BytesIO(data), map_location="cpu", pickle_module=loader)["state_dict"])
    model.head.decoder.decode_visibility = True
    return model.eval()


def shoulder_coordinates(x, y):
    """Return Cartesian offsets (right and up positive) in shoulder widths for one pose."""
    xy = np.asarray([x, y], dtype=np.float64)
    span = np.linalg.norm(xy[:, 5] - xy[:, 6])
    if not np.isfinite(span) or span <= 1e-8:
        return None, None
    local = (xy - xy[:, 5:7].mean(axis=1, keepdims=True)) / span
    return local[0].tolist(), (-local[1]).tolist()


def upgrade_coordinates(db):
    """Backfill existing poses once, including any earlier image-axis prototype."""
    for column in ("x_tilde", "y_tilde"):
        if column not in db.table("frames").columns:
            db.execute(f"ALTER TABLE frames ADD COLUMN {column} DOUBLE[133]")
    db.execute("CREATE TABLE IF NOT EXISTS s2d_metadata (name VARCHAR PRIMARY KEY, value VARCHAR)")
    version = db.execute("SELECT value FROM s2d_metadata WHERE name='coordinates'").fetchone()
    if version:
        if version[0] != "shoulder_midpoint_y_up_v1":
            raise ValueError("Unknown coordinate convention")
        return
    # SQL arrays start at one. Use the original pixels even if a prototype
    # already populated the derived columns with a downward-positive axis.
    db.execute("""
        UPDATE frames SET
          x_tilde = CASE WHEN sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2) > 1e-8
            THEN list_transform(x, z -> (z - (x[6]::DOUBLE+x[7])/2) /
              sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2)) END,
          y_tilde = CASE WHEN sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2) > 1e-8
            THEN list_transform(y, z -> ((y[6]::DOUBLE+y[7])/2 - z) /
              sqrt((x[6]::DOUBLE-x[7])^2 + (y[6]::DOUBLE-y[7])^2)) END
    """)
    db.execute("INSERT INTO s2d_metadata VALUES ('coordinates','shoulder_midpoint_y_up_v1')")


def prepare(db, meta, multi=False):
    names = meta["keypoint_id2name"]
    if set(names) != set(range(133)) or names[91] != "left_hand_root" or names[112] != "right_hand_root":
        raise ValueError("Expected 133 COCO WholeBody keypoints")
    groups = ["general/pose"] * 23 + ["face"] * 68 + ["hand_left"] * 21 + ["right_hand"] * 21
    entries = []
    for i, group in enumerate(groups):
        name = names[i]
        prefix = name.split("_")[0]
        side = prefix if prefix in ("left", "right") else ("center" if i == 0 else None)
        entries.append((i, name, group, side))
    db.begin()
    db.execute("""CREATE TABLE IF NOT EXISTS frames(
        video VARCHAR, sha256 VARCHAR, frame INTEGER, seconds DOUBLE, width INTEGER, height INTEGER,
        x FLOAT[133], y FLOAT[133], confidence FLOAT[133], visibility FLOAT[133],
        PRIMARY KEY(video,frame))""")
    if "visibility" not in db.table("frames").columns:
        db.execute("ALTER TABLE frames ADD COLUMN visibility FLOAT[133]")
    upgrade_coordinates(db)
    db.execute("""CREATE OR REPLACE TABLE keypoint_dictionary(
        keypoint INTEGER PRIMARY KEY, keypoint_name VARCHAR UNIQUE, keypoint_type VARCHAR, side VARCHAR)""")
    db.executemany("INSERT INTO keypoint_dictionary VALUES (?,?,?,?)", entries)
    db.execute("""CREATE OR REPLACE TABLE skeleton_links(
        link_id INTEGER PRIMARY KEY, start_keypoint INTEGER, end_keypoint INTEGER)""")
    db.executemany("INSERT INTO skeleton_links VALUES (?,?,?)",
                   [(i, int(a), int(b)) for i, (a, b) in enumerate(meta["skeleton_links"])])
    points = Path(__file__).with_name("keypoints.sql").read_text()
    coords = Path(__file__).with_name("coordinates.sql").read_text()
    if multi:
        points = points.replace("/*person_fields*/", "f.person_id, f.track_id, f.bbox, f.bbox_score, f.echo_r,")
        coords = coords.replace("/*track_field*/", "track_id,").replace("/*track_key*/", ",track_id")
    db.execute(points)
    db.execute(coords)
    db.commit()


def process(args, hopper=Path("/hopper")):
    files = sorted(p for p in hopper.iterdir()
                   if p.suffix.lower() == ".mp4" and not p.is_symlink() and p.is_file()
                   and (not args.video or p.name in args.video))
    if not files or set(args.video) - {p.name for p in files}:
        raise SystemExit("Check the MP4 filenames in hopper/")
    if getattr(args, "multi", False):
        from multi import run
        return run(args, files)
    torch.set_num_threads(args.threads)
    cv2.setNumThreads(1)
    model = load_model()
    db = duckdb.connect(str(OUT / "poses.duckdb"), config={"threads": 2})
    prepare(db, model.dataset_meta)
    started = time.monotonic()
    done = total = 0
    for path in files:
        digest = hashlib.sha256()
        with path.open("rb") as src:
            for chunk in iter(lambda: src.read(1048576), b""):
                digest.update(chunk)
        sha = digest.hexdigest()
        saved = dict(db.execute("SELECT frame,sha256 FROM frames WHERE video=?", [path.name]).fetchall())
        if set(saved.values()) - {sha}:
            raise ValueError(f"File contents changed for {path.name}")
        complete = {row[0] for row in db.execute(
            "SELECT frame FROM frames WHERE video=? AND visibility IS NOT NULL", [path.name]).fetchall()}
        with av.open(str(path)) as video:
            expected = video.streams.video[0].frames
            total += expected
            seen = 0
            pending = []
            for i, frame in enumerate(video.decode(video=0)):
                if args.limit and i >= args.limit:
                    break
                seen += 1
                png = OUT / "frames" / path.stem / f"{i:06}.png"
                annotated = OUT / "overlay" / path.stem / png.name
                need_overlay = args.overlay and not annotated.exists()
                need_png = args.png and not png.exists()
                if i in complete and not need_png and not need_overlay:
                    continue
                image = frame.to_ndarray(format="bgr24")
                if need_png:
                    write_png(png, image)
                if i in complete:
                    if need_overlay:
                        x, y, scores = db.execute(
                            "SELECT x,y,confidence FROM frames WHERE video=? AND frame=?",
                            [path.name, i]).fetchone()
                        write_png(annotated, overlay(image, np.column_stack((x, y)), scores))
                    continue
                result = inference_topdown(model, image)[0].pred_instances
                xy, score = result.keypoints[0], result.keypoint_scores[0]
                if xy.shape != (133, 2) or score.shape != (133,) or not np.isfinite(xy).all() or not np.isfinite(score).all():
                    raise ValueError((path, i))
                visibility = result.keypoints_visible[0]
                if visibility.shape != (133,) or not np.isfinite(visibility).all():
                    raise ValueError(f"Invalid visibility in {path.name}, {i}")
                if need_overlay:
                    write_png(annotated, overlay(image, xy, score))
                pending.append((path.name, sha, i, frame.time, frame.width, frame.height,
                                xy[:, 0].tolist(), xy[:, 1].tolist(), score.tolist(), visibility.tolist(), i in saved))
                done += 1
                if len(pending) == 32:
                    save(db, pending)
                    print(f"{path.name} {seen}/{expected} · {done/(time.monotonic()-started):.2f} fps")
            save(db, pending)
            target = min(args.limit, expected) if args.limit else expected
            if not seen or (target and seen != target):
                raise ValueError(f"{path.name}: {seen} frames out of {target}")
            print(f"{path.name} · verified {seen}/{expected}")
    elapsed = time.monotonic() - started
    db.close()
    print(f"{done} new frames in {elapsed:.1f} s")
    if done:
        print(f"{done/elapsed:.2f} fps · estimated total time for {total} frames: {total*elapsed/done/60:.1f} min")


def save(db, rows):
    if rows:
        db.begin()
        new = [row[:-1] for row in rows if not row[-1]]
        updates = [(row[9], row[0], row[2]) for row in rows if row[-1]]
        if new:
            db.executemany("""INSERT INTO frames
                (video,sha256,frame,seconds,width,height,x,y,confidence,visibility,x_tilde,y_tilde)
                VALUES (?,?,?,?,?,?,?,?,?,?,?,?)""",
                [(*row, *shoulder_coordinates(row[6], row[7])) for row in new])
        if updates:
            db.executemany("UPDATE frames SET visibility=? WHERE video=? AND frame=? AND visibility IS NULL",
                           updates)
        db.commit()
        rows.clear()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="RTMPose-X WholeBody on CPU")
    parser.add_argument("--threads", type=int, default=6, help="PyTorch threads")
    parser.add_argument("--limit", type=int, default=0, help="first N frames per video, 0 for all")
    parser.add_argument("--video", action="append", default=[], help="MP4 filename, repeatable")
    parser.add_argument("--png", action="store_true", help="save clean PNG frames")
    parser.add_argument("--overlay", action="store_true", help="save annotated PNGs")
    parser.add_argument("--multi", action="store_true")
    parser.add_argument("--threshold", type=float, default=.60)
    parser.add_argument("--max-people", type=int, default=0)
    parser.add_argument("--min-track-frames", type=int, default=5)
    args = parser.parse_args()
    if args.min_track_frames < 1:
        parser.error("--min-track-frames must be at least 1")
    if args.max_people < 0 or (not args.multi and (args.max_people or args.threshold != .60)):
        parser.error("--max-people must be >=0 and detector flags require --multi")
    if not 0.05 <= args.threshold <= 1:
        parser.error("--threshold must be between 0.05 and 1")
    if args.threads < 1 or args.limit < 0:
        parser.error("Expected --threads >= 1 and --limit >= 0")
    process(args)
